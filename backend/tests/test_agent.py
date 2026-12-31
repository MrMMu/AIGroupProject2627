"""Tests for the agent, using the practice model.

Read these as examples of how to test your own work. Each test starts a
conversation through the same addresses the web page uses.
"""
import json
import sqlite3

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app import agent, config, llm


def send(client, session_id, text):
    return client.post("/api/chat", json={"session_id": session_id, "message": text})


def types(result):
    return [event["type"] for event in result["events"]]


def test_health_reports_the_practice_model_and_never_a_key(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["provider"] == "mock"
    assert isinstance(body["tools"], list)
    assert "key" not in json.dumps(body).lower().replace("no key", "")


def test_a_plain_message_gets_a_reply_and_shows_the_instructions(client, session_id):
    result = send(client, session_id, "hello there").json()
    assert "practice model" in result["reply"]
    assert "careers assistant" in result["reply"]  # the first line of the instructions
    assert result["pending_approval"] is None
    assert types(result) == ["user_message", "model_call", "reply"]
    assert set(result) == {"session_id", "reply", "events", "pending_approval"}


def test_a_model_call_is_recorded_with_its_step_and_its_token_counts(client, session_id):
    result = send(client, session_id, "hello there").json()
    call = result["events"][1]
    assert call["type"] == "model_call" and call["step"] == 1
    assert call["prompt_tokens"] > 0 and call["completion_tokens"] > 0


def test_the_conversation_is_kept_by_the_back_end(client, session_id):
    send(client, session_id, "first message")
    result = send(client, session_id, "second message").json()
    # instructions + person + model + person = 4 messages in the second call
    assert "I was sent 4 messages" in result["reply"]
    seen = client.get(f"/api/session/{session_id}/messages").json()["messages"]
    assert [m["role"] for m in seen] == ["system", "user", "assistant", "user", "assistant"]
    assert seen[1]["content"] == "first message"


def test_the_model_is_sent_langchain_messages_instructions_first(client, session_id, scripted):
    model = scripted("first answer", "second answer")
    send(client, session_id, "one")
    assert send(client, session_id, "two").json()["reply"] == "second answer"
    kinds = [type(message) for message in model.calls[1]]
    assert kinds == [SystemMessage, HumanMessage, AIMessage, HumanMessage]
    assert [message.content for message in model.calls[1][1:]] == ["one", "first answer", "two"]


def test_two_conversations_do_not_see_each_other(client, session_id):
    other = client.post("/api/session", json={}).json()["session_id"]
    send(client, session_id, "first message")
    assert "I was sent 2 messages" in send(client, other, "hello").json()["reply"]


def test_an_uploaded_cv_is_passed_to_the_model_as_background(client, session_id):
    files = {"file": ("cv.txt", b"Sam Example\nSkills: Python, SQL", "text/plain")}
    response = client.post("/api/cv", data={"session_id": session_id}, files=files)
    assert response.status_code == 200 and response.json()["characters"] > 10
    seen = client.get(f"/api/session/{session_id}/messages").json()["messages"]
    # Only the team's own instructions are "system". A CV is text from outside.
    assert [m["role"] for m in seen] == ["system", "user"]
    assert "Python" in seen[1]["content"] and "SQL" in seen[1]["content"]


def test_an_unsupported_cv_file_is_refused_with_a_clear_message(client, session_id):
    files = {"file": ("cv.exe", b"not a cv", "application/octet-stream")}
    response = client.post("/api/cv", data={"session_id": session_id}, files=files)
    assert response.status_code == 400
    assert "upload a" in response.json()["detail"]


def test_an_unknown_conversation_gives_a_clear_error(client):
    response = send(client, "no-such-id", "hello")
    assert response.status_code == 404


def test_approval_with_nothing_waiting_is_refused(client, session_id):
    response = client.post("/api/approval", json={"session_id": session_id, "approved": True})
    assert response.status_code == 409
    assert client.get(f"/api/session/{session_id}/messages").json()["pending_approval"] is None


def test_a_model_failure_is_reported_and_the_message_is_not_kept(client, session_id, scripted):
    scripted(llm.ModelError("The model could not be reached: test"))
    response = send(client, session_id, "hello")
    assert response.status_code == 502
    assert "could not be reached" in response.json()["detail"]
    assert "send it again" in response.json()["detail"]
    kept = client.get(f"/api/session/{session_id}/messages").json()["messages"]
    assert [message["role"] for message in kept] == ["system"]  # the instructions, and nothing the person said


def test_a_model_failure_later_on_keeps_what_was_said_before(client, session_id, scripted):
    scripted("a first answer", RuntimeError("something odd"))
    send(client, session_id, "one")
    response = send(client, session_id, "two")
    assert response.status_code == 502 and "send it again" in response.json()["detail"]
    # An error nobody planned for is still put in plain words, and nothing of it reaches the page.
    assert "something unexpected went wrong" in response.json()["detail"]
    assert "something odd" not in response.json()["detail"]
    seen = client.get(f"/api/session/{session_id}/messages").json()["messages"]
    assert [m["role"] for m in seen] == ["system", "user", "assistant"]


def test_a_model_failure_is_written_to_the_log(client, log, session_id, scripted):
    scripted(llm.ModelError("The model could not be reached: test"))
    send(client, session_id, "hello")
    connection = sqlite3.connect(log)
    rows = connection.execute("SELECT type, details FROM events ORDER BY id").fetchall()
    connection.close()
    assert [row[0] for row in rows] == ["session_started", "user_message", "error"]
    assert json.loads(rows[-1][1]) == {"message": "The model could not be reached: test"}


def test_a_model_that_declines_still_gives_the_person_an_answer(client, session_id, scripted):
    scripted(AIMessage(content="", additional_kwargs={"refusal": "I cannot help with that."}))
    assert send(client, session_id, "hello").json()["reply"] == "I cannot help with that."


def test_events_are_logged_with_the_participant_code_and_no_cv_text(client, session_id):
    files = {"file": ("cv.txt", b"SECRET-CV-CONTENT Python", "text/plain")}
    client.post("/api/cv", data={"session_id": session_id}, files=files)
    send(client, session_id, "hello log")
    connection = sqlite3.connect(config.LOG_DB)
    rows = connection.execute(
        "SELECT participant_code, type, details FROM events WHERE session_id = ?", (session_id,)
    ).fetchall()
    connection.close()
    assert {row[0] for row in rows} == {"P01"}
    assert {"session_started", "cv_uploaded", "user_message", "model_call", "reply"} <= {r[1] for r in rows}
    assert not any("SECRET-CV-CONTENT" in row[2] for row in rows)
