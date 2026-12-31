"""Checks the code path that talks to a real model provider, without spending money.

A tiny stand-in server (stand_in.py, beside this file) is started on this
machine. It speaks the same protocol as the real provider but answers with the
practice model. The back end is then pointed at it, so that LangChain's
ChatOpenAI and OpenAIEmbeddings send the request and read the reply the same
way they would with the real service.

This proves the plumbing. It does not prove that a real model behaves well:
only testing with your own key does that.
"""
import pytest
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import BaseModel

import stand_in
from app import config, llm, practice_model
from stand_in import seen_requests


@pytest.fixture()
def real_client_pointed_at_stand_in(monkeypatch):
    server, thread, port = stand_in.start()
    monkeypatch.setattr(config, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key-not-real")
    monkeypatch.setattr(config, "OPENAI_BASE_URL", f"http://127.0.0.1:{port}/v1")
    monkeypatch.setattr(config, "MODEL", "test-model")
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "test-embedding-model")
    seen_requests.clear()
    yield
    server.should_exit = True
    thread.join(timeout=5)


def send(client, session_id, text):
    return client.post("/api/chat", json={"session_id": session_id, "message": text})


def test_with_a_key_the_model_is_the_real_client_made_once(real_client_pointed_at_stand_in, monkeypatch):
    model = llm.chat_model()
    assert isinstance(model, ChatOpenAI) and model is llm.chat_model()
    assert model.max_retries == 0 and model.model_name == "test-model"
    assert llm.describe() == {"provider": "openai", "model": "test-model"}
    monkeypatch.setattr(config, "MODEL", "another-model")  # a changed setting gives a new object
    assert llm.chat_model() is not model and llm.chat_model().model_name == "another-model"
    # OpenAI's own settings are not sent to another provider. With OpenAI every call goes the same way.
    assert model.reasoning_effort is None and model.use_responses_api is False
    monkeypatch.setattr(config, "OPENAI_BASE_URL", "")
    monkeypatch.setattr(config, "REASONING_EFFORT", "none")
    assert llm.chat_model().reasoning_effort == "none" and llm.chat_model().use_responses_api is False
    monkeypatch.setattr(config, "REASONING_EFFORT", "")
    assert llm.chat_model().reasoning_effort is None and llm.chat_model().use_responses_api is False
    # Without that last setting LangChain would send tools for a model of this name another way.
    monkeypatch.setattr(config, "MODEL", "gpt-6-luna")
    assert not llm.chat_model()._use_responses_api({"tools": [{"type": "function"}]})


def test_a_plain_reply_travels_through_the_real_client(client, session_id, real_client_pointed_at_stand_in):
    result = send(client, session_id, "hello").json()
    assert "practice model" in result["reply"]
    sent = seen_requests[0]
    assert sent["authorization"] == "Bearer test-key-not-real"
    assert sent["body"]["model"] == "test-model"
    assert [message["role"] for message in sent["body"]["messages"]] == ["system", "user"]
    assert sent["body"]["messages"][1]["content"] == "hello"
    # The token counts the provider sends back are the ones that reach the log.
    call = result["events"][1]
    assert call["type"] == "model_call" and call["prompt_tokens"] > 0 and call["completion_tokens"] > 0


def test_the_whole_conversation_is_sent_again_on_every_call(client, session_id, real_client_pointed_at_stand_in):
    send(client, session_id, "one")
    send(client, session_id, "two")
    assert [message["role"] for message in seen_requests[1]["body"]["messages"]] == ["system", "user", "assistant", "user"]


def test_a_missing_key_gives_a_clear_message(client, session_id, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "")
    response = send(client, session_id, "hello")
    assert response.status_code == 502
    assert "No model key found" in response.json()["detail"]


def test_an_unreachable_provider_gives_a_clear_message(client, session_id, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key-not-real")
    monkeypatch.setattr(config, "OPENAI_BASE_URL", "http://127.0.0.1:9/v1")  # nothing listens here
    response = send(client, session_id, "hello")
    assert response.status_code == 502
    assert "could not be reached" in response.json()["detail"] and "no connection" in response.json()["detail"]
    assert "send it again" in response.json()["detail"]


def test_a_wrong_key_gives_a_plain_message_with_no_part_of_the_key(
    client, session_id, real_client_pointed_at_stand_in, monkeypatch, capsys
):
    monkeypatch.setattr(config, "OPENAI_API_KEY", stand_in.WRONG_KEY)
    response = send(client, session_id, "hello")
    assert response.status_code == 502
    detail = response.json()["detail"]
    assert "did not accept the key" in detail
    assert "sk-" not in detail and "1234" not in detail
    printed = capsys.readouterr().out  # the provider's wording goes to the terminal, with the key hidden
    assert "AuthenticationError" in printed and "sk-wrong" not in printed and "1234" not in printed


def test_a_provider_that_quotes_the_whole_key_does_not_get_it_onto_the_page_or_into_the_terminal(
    client, session_id, real_client_pointed_at_stand_in, monkeypatch, capsys
):
    monkeypatch.setattr(config, "OPENAI_API_KEY", stand_in.QUOTED_KEY)  # a key that does not begin sk-
    detail = send(client, session_id, "hello").json()["detail"]
    printed = capsys.readouterr().out
    assert "did not accept the key" in detail and stand_in.QUOTED_KEY not in detail
    assert "AuthenticationError" in printed and "(hidden)" in printed and stand_in.QUOTED_KEY not in printed


def test_a_provider_that_takes_too_long_is_given_up_on_after_one_attempt(
    client, session_id, real_client_pointed_at_stand_in, monkeypatch
):
    monkeypatch.setattr(config, "MODEL", stand_in.SLOW_MODEL)
    monkeypatch.setattr(config, "MODEL_TIMEOUT", 0.3)
    response = send(client, session_id, "hello")
    assert response.status_code == 502
    assert "no answer arrived within the time limit (0.3 s)" in response.json()["detail"]
    assert len(seen_requests) == 1  # it was not tried again: the time limit means what it says


def test_an_unknown_model_names_the_setting_to_check(client, session_id, real_client_pointed_at_stand_in, monkeypatch):
    monkeypatch.setattr(config, "MODEL", "no-such-model")
    detail = send(client, session_id, "hello").json()["detail"]
    assert "does not know a model called 'no-such-model'" in detail and "MODEL in your .env" in detail


def test_a_model_that_declines_still_gives_the_person_an_answer(client, session_id, real_client_pointed_at_stand_in):
    result = send(client, session_id, "please decline this").json()
    assert result["reply"] == "I cannot help with that."


def test_what_a_provider_rejects_is_explained_and_not_quoted(real_client_pointed_at_stand_in, capsys):
    from langchain_core.messages import ToolMessage

    with pytest.raises(Exception) as caught:
        llm.chat_model().invoke([HumanMessage("hi"), ToolMessage("a result", tool_call_id="call_nobody")])
    words = llm.explain(caught.value)
    assert words == "The model could not be reached: the provider rejected the request. The reason is printed in the back end's terminal."
    assert "no tool request asked for" in capsys.readouterr().out


def test_structured_output_travels_through_the_real_client(real_client_pointed_at_stand_in):
    class Person(BaseModel):
        summary: str
        skills: list[str]

    person = llm.chat_model().with_structured_output(Person).invoke("I know Python and SQL.")
    assert isinstance(person, Person) and person.skills == ["Python", "SQL"]
    wanted = seen_requests[0]["body"]["response_format"]
    assert wanted["type"] == "json_schema" and set(wanted["json_schema"]["schema"]["properties"]) == {"summary", "skills"}


def test_a_stream_travels_through_the_real_client(real_client_pointed_at_stand_in):
    pieces = [piece.content for piece in llm.chat_model().stream("hello") if piece.content]
    assert len(pieces) > 10 and "".join(pieces).startswith("[practice model] I am not a real language model")
    assert seen_requests[0]["body"]["stream"] is True


def test_embeddings_travel_through_the_real_client(real_client_pointed_at_stand_in):
    texts = ["how long should a CV be", "preparing for an interview", "how long should a CV be"]
    embeddings = llm.embeddings()
    assert isinstance(embeddings, OpenAIEmbeddings) and embeddings is llm.embeddings()
    vectors = embeddings.embed_documents(texts)
    assert vectors == practice_model.PracticeEmbeddings().embed_documents(texts)
    assert vectors[0] == vectors[2] != vectors[1]
    sent = seen_requests[0]
    assert sent["authorization"] == "Bearer test-key-not-real"
    # The texts themselves are sent, which is what a server that is not OpenAI's needs.
    assert sent["body"]["model"] == "test-embedding-model" and sent["body"]["input"] == texts
    assert embeddings.embed_query("preparing for an interview") == vectors[1]


def test_many_texts_are_embedded_in_batches(real_client_pointed_at_stand_in, monkeypatch):
    monkeypatch.setattr(practice_model, "EMBEDDING_SIZE", 8)  # small vectors keep this test quick
    texts = [f"passage number {number}" for number in range(105)]
    assert llm.embeddings().embed_documents(texts) == practice_model.PracticeEmbeddings().embed_documents(texts)
    assert [len(request["body"]["input"]) for request in seen_requests] == [100, 5]


def test_an_unknown_embedding_model_names_the_setting_to_check(real_client_pointed_at_stand_in, monkeypatch):
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "no-such-embedding-model")
    with pytest.raises(Exception) as caught:
        llm.embeddings().embed_documents(["anything"])
    words = llm.explain(caught.value, config.EMBEDDING_MODEL, "EMBEDDING_MODEL")
    assert "no-such-embedding-model" in words and "EMBEDDING_MODEL in your .env" in words
    assert "EMBEDDING_MODEL=mock" in words


def test_an_embedding_model_that_takes_too_long_is_given_up_on_after_one_attempt(real_client_pointed_at_stand_in, monkeypatch):
    monkeypatch.setattr(config, "EMBEDDING_MODEL", stand_in.SLOW_MODEL)
    monkeypatch.setattr(config, "MODEL_TIMEOUT", 0.3)
    with pytest.raises(Exception) as caught:
        llm.embeddings().embed_documents(["anything"])
    assert "no answer arrived within the time limit (0.3 s)" in llm.explain(caught.value, config.EMBEDDING_MODEL, "EMBEDDING_MODEL")
    assert len(seen_requests) == 1


def test_a_wrong_key_for_embeddings_gives_a_plain_message_with_no_part_of_the_key(
    real_client_pointed_at_stand_in, monkeypatch
):
    monkeypatch.setattr(config, "OPENAI_API_KEY", stand_in.WRONG_KEY)
    with pytest.raises(Exception) as caught:
        llm.embeddings().embed_documents(["anything"])
    words = llm.explain(caught.value)
    assert "did not accept the key" in words
    assert "sk-" not in words and "1234" not in words


def test_embedding_model_mock_uses_the_practice_vectors_and_calls_nobody(real_client_pointed_at_stand_in, monkeypatch):
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "mock")
    assert llm.embeddings().embed_documents(["a placement year"]) == practice_model.PracticeEmbeddings().embed_documents(["a placement year"])
    assert seen_requests == []
