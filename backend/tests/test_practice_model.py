"""Checks the practice model: the fixed rules it follows, and what it refuses.

The practice model is not a language model. These tests pin down what it does,
so that you can rely on it while you build, and so that you know what it cannot do.
"""
import json

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from pydantic import BaseModel

from app import llm, practice_model
from app.practice_model import PracticeChatModel, Rejected


@tool
def get_todays_date() -> str:
    """Returns today's date."""
    return "Friday 01 January 2027"


@tool
def save_note(text: str) -> str:
    """Saves a short note."""
    return "Note saved."


def with_tools():
    return PracticeChatModel().bind_tools([get_todays_date, save_note])


def answer(model, messages, reply):
    """The conversation after every tool request in `reply` has been answered with 'done'."""
    return [*messages, reply, *[ToolMessage("done " + call["name"], tool_call_id=call["id"]) for call in reply.tool_calls]]


def test_it_is_the_model_in_use_when_there_is_no_key():
    assert isinstance(llm.chat_model(), PracticeChatModel)
    assert llm.chat_model() is llm.chat_model()  # made once
    assert llm.describe() == {"provider": "mock", "model": "practice model (no key, no cost)"}


def test_it_says_what_it_is_and_quotes_the_first_line_of_its_instructions():
    reply = PracticeChatModel().invoke([SystemMessage("You help students.\nBe brief."), HumanMessage("Hello")])
    assert reply.content.startswith("[practice model] I am not a real language model")
    assert 'My instructions begin: "You help students."' in reply.content and "Be brief" not in reply.content
    assert 'You said: "Hello"' in reply.content and "I was sent 2 messages" in reply.content
    assert "I was sent 1 message in" in PracticeChatModel().invoke("Hello").content


def test_it_only_asks_for_tools_it_has_been_given():
    plain = PracticeChatModel()
    assert not plain.invoke("what is the date today?").tool_calls
    assert not plain.invoke("please remember this").tool_calls
    assert "Try asking" not in plain.invoke("hello").content
    assert with_tools().invoke("what is the date today?").tool_calls[0]["name"] == "get_todays_date"
    call = with_tools().invoke("please remember: ring careers").tool_calls[0]
    assert call["name"] == "save_note" and call["args"] == {"text": "please remember: ring careers"}
    assert "Try asking what today's date is or asking me to save a note." in with_tools().invoke("hello").content


def test_binding_tools_gives_a_copy_and_leaves_the_first_model_alone():
    plain = PracticeChatModel()
    bound = plain.bind_tools([get_todays_date])
    assert bound is not plain and plain.tools == []
    assert [spec["function"]["name"] for spec in bound.tools] == ["get_todays_date"]


def test_after_a_tool_has_run_it_reports_what_came_back():
    model = with_tools()
    messages = [HumanMessage("what is the date today?")]
    first = model.invoke(messages)
    second = model.invoke(answer(model, messages, first))
    assert second.content == "[practice model] The tool returned: done get_todays_date" and not second.tool_calls


def test_the_tool_command_asks_for_exactly_that_tool():
    call = with_tools().invoke('/tool save_note {"text": "hello"}').tool_calls[0]
    assert (call["name"], call["args"]) == ("save_note", {"text": "hello"}) and call["id"].startswith("call_")
    assert with_tools().invoke("/tool get_todays_date").tool_calls[0]["args"] == {}
    # It asks even for a tool that does not exist: a real model can do that too.
    assert with_tools().invoke("/tool no_such_tool {}").tool_calls[0]["name"] == "no_such_tool"
    for wrong in ("/tool save_note {not json", '/tool save_note ["a list"]', "/tool", '/tool save_note {} or /tool x'):
        reply = with_tools().invoke(wrong)
        assert not reply.tool_calls and "must be a valid JSON object" in reply.content
    assert not with_tools().invoke("please use /tool save_note").tool_calls  # only as the whole message


def test_then_asks_for_tools_one_after_another_in_one_turn():
    model = with_tools()
    messages = [HumanMessage('/tool get_todays_date then /tool save_note {"text": "now and then"}')]
    first = model.invoke(messages)
    assert [call["name"] for call in first.tool_calls] == ["get_todays_date"]
    messages = answer(model, messages, first)
    second = model.invoke(messages)
    assert [(call["name"], call["args"]) for call in second.tool_calls] == [("save_note", {"text": "now and then"})]
    last = model.invoke(answer(model, messages, second))
    assert last.content == "[practice model] The tool returned: done get_todays_date | done save_note"


def test_and_asks_for_several_tools_in_one_reply():
    model = with_tools()
    messages = [HumanMessage('/tool get_todays_date and /tool save_note {"text": "x"}')]
    first = model.invoke(messages)
    assert [call["name"] for call in first.tool_calls] == ["get_todays_date", "save_note"]
    assert len({call["id"] for call in first.tool_calls}) == 2
    assert "done get_todays_date | done save_note" in model.invoke(answer(model, messages, first)).content


def test_a_new_turn_starts_from_the_persons_newest_message():
    model = with_tools()
    messages = [HumanMessage("/tool get_todays_date")]
    messages = answer(model, messages, model.invoke(messages))
    messages += [model.invoke(messages), HumanMessage("hello again")]
    assert 'You said: "hello again"' in model.invoke(messages).content


def test_a_context_and_a_question_are_answered_by_quoting_the_closest_sentence():
    prompt = ChatPromptTemplate.from_template("Use the context.\n\nContext:\n{context}\n\nQuestion: {question}\n\nAnswer:")
    chain = prompt | PracticeChatModel() | StrOutputParser()
    context = "Keep your CV to two pages. Use a plain font.\nReferees can be given on request."
    assert '"Keep your CV to two pages."' in chain.invoke({"context": context, "question": "How long should my CV be?"})
    assert "Nothing in the context" in chain.invoke({"context": "Bananas are yellow.", "question": "How long should my CV be?"})
    # A line that only names where a passage came from is not a sentence to quote, however many words it shares.
    labelled = "[writing-a-cv.md]\nKeep your CV to two pages."
    assert '"Keep your CV to two pages."' in chain.invoke({"context": labelled, "question": "What about writing a CV?"})


def test_it_fills_in_a_class_by_rule_and_says_who_made_it():
    class Job(BaseModel):
        title: str
        months: int

    class Profile(BaseModel):
        summary: str
        skills: list[str]
        experience: list[Job]
        latest: Job
        gaps: list[str]
        notes: str | None

    cv = "I use Python and Excel every day, and I am learning machine learning."
    instructions = SystemMessage("List the skills, for example SQL.")  # its instructions are not the CV
    profile = PracticeChatModel().with_structured_output(Profile).invoke([instructions, HumanMessage(cv)])
    assert isinstance(profile, Profile)
    assert profile.skills == ["Python", "Excel", "machine learning"]
    assert "practice model" in profile.summary
    assert profile.experience == [] and profile.gaps == [] and profile.notes is None
    assert profile.latest == Job(title="", months=0)
    as_dictionary = PracticeChatModel().with_structured_output(Profile.model_json_schema()).invoke(cv)
    assert as_dictionary == profile.model_dump()
    both = PracticeChatModel().with_structured_output(Profile, include_raw=True).invoke(cv)
    assert both["parsed"] == profile and json.loads(both["raw"].content) == profile.model_dump()
    assert both["raw"].usage_metadata["input_tokens"] > 0


def test_a_rule_of_your_own_can_fill_in_a_field(monkeypatch):
    class Card(BaseModel):
        shout: str

    monkeypatch.setitem(practice_model.FIELD_RULES, "shout", lambda text: text.upper())
    assert PracticeChatModel().with_structured_output(Card).invoke("hello").shout == "HELLO"


def test_it_streams_word_by_word_and_a_tool_request_in_one_piece():
    pieces = list(PracticeChatModel().stream("Hello"))
    whole = PracticeChatModel().invoke("Hello")
    assert len(pieces) > 10 and pieces[0].content == "[practice "
    assert "".join(piece.content for piece in pieces) == whole.content
    total = pieces[0]
    for piece in pieces[1:]:
        total = total + piece
    assert total.usage_metadata == whole.usage_metadata  # the counts arrive too
    asked = [piece for piece in with_tools().stream("what is the date?") if piece.tool_call_chunks]
    assert len(asked) == 1 and asked[0].tool_calls[0]["name"] == "get_todays_date"


def test_it_counts_tokens_roughly_and_more_is_sent_as_the_conversation_grows():
    model = PracticeChatModel()
    short = model.invoke([HumanMessage("Hello")])
    longer = model.invoke([HumanMessage("Hello"), short, HumanMessage("Hello again, with rather more words")])
    assert llm.usage(short) == {"prompt_tokens": 2, "completion_tokens": len(short.content) // 4 + 1}
    assert llm.usage(longer)["prompt_tokens"] > llm.usage(short)["prompt_tokens"] + llm.usage(short)["completion_tokens"]
    # The descriptions of the tools are sent on every call, so they are counted too.
    assert llm.usage(with_tools().invoke("Hello"))["prompt_tokens"] > 50
    assert llm.usage(AIMessage("no counts on this one")) == {"prompt_tokens": 0, "completion_tokens": 0}


def test_it_refuses_a_tool_request_that_was_never_answered():
    model = with_tools()
    asked = model.invoke("what is the date")
    with pytest.raises(Rejected, match="never answered"):
        model.invoke([HumanMessage("what is the date"), asked, HumanMessage("hello?")])
    with pytest.raises(Rejected, match="never answered"):
        model.invoke([HumanMessage("what is the date"), asked])
    both = model.invoke("/tool get_todays_date and /tool save_note {}")
    half = [HumanMessage("x"), both, ToolMessage("done", tool_call_id=both.tool_calls[0]["id"])]
    with pytest.raises(Rejected, match="1 tool request"):
        model.invoke(half)
    with pytest.raises(Rejected, match="never answered"):
        model.with_structured_output({"type": "object", "properties": {}}).invoke(half)


def test_it_refuses_a_tool_result_that_nobody_asked_for():
    with pytest.raises(Rejected, match="no tool request asked for"):
        PracticeChatModel().invoke([HumanMessage("hi"), ToolMessage("a result", tool_call_id="call_nobody")])


def test_it_refuses_tools_a_provider_would_not_accept():
    def spec(name, parameters):
        return {"type": "function", "function": {"name": name, "description": "test", "parameters": parameters}}

    fine = {"type": "object", "properties": {}}
    with pytest.raises(Rejected, match="letters, digits, underscores and hyphens"):
        PracticeChatModel().bind_tools([spec("find jobs!", fine)]).invoke("hi")
    with pytest.raises(Rejected, match="JSON Schema object"):
        PracticeChatModel().bind_tools([spec("find_jobs", {"query": "string"})]).invoke("hi")
    with pytest.raises(Rejected, match="two of them are called 'find_jobs'"):
        PracticeChatModel().bind_tools([spec("find_jobs", fine), spec("find_jobs", fine)]).invoke("hi")
    assert PracticeChatModel().bind_tools([spec("find-jobs_2", fine)]).invoke("hi").content


def test_a_refusal_reaches_the_person_in_plain_words(client, session_id, scripted):
    # The agent's model is the practice model, sent a conversation with a tool result nobody asked for.
    scripted(lambda messages: PracticeChatModel().invoke([*messages, ToolMessage("a result", tool_call_id="call_nobody")]))
    response = client.post("/api/chat", json={"session_id": session_id, "message": "hello"})
    assert response.status_code == 502
    assert response.json()["detail"].startswith("The practice model rejected the conversation, as a real provider would")


def test_json_mode_gives_a_profile_shaped_object_and_needs_the_word_json():
    asked = [SystemMessage("Return a JSON object with the keys summary and skills."), HumanMessage("I know Python and SQL.")]
    answer = json.loads(practice_model.json_mode_reply(asked))
    assert answer["skills"] == ["Python", "SQL"] and set(answer) == {"summary", "skills", "experience", "education", "gaps"}
    with pytest.raises(Rejected, match="must contain the word JSON"):
        practice_model.json_mode_reply([HumanMessage("I know Python and SQL.")])
