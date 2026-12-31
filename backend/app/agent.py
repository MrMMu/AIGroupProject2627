"""The agent. This file is the heart of the project: read it slowly.

THIS WEEK it is a simple chatbot that remembers the conversation. One turn:

    1. Add the person's message to the conversation.
    2. Send the instructions and the WHOLE conversation so far to the model.
    3. Add the model's reply to the conversation, and show it.

The model itself remembers nothing between calls. The conversation is kept
here, in a Session, and sent again in full every time.

Everything that happens is recorded as an "event", so the web page can show
the person what the agent is doing, and so your user study has a record of it.

This file grows with the module. In week 3 the model is given tools and this
file gains a loop. In week 5 the loop becomes a graph that can pause and ask
the person before it acts. In week 6 it becomes the full agent.
"""
import uuid
from dataclasses import dataclass, field

from langchain_core.messages import HumanMessage, SystemMessage

from . import llm, logs, prompts


@dataclass
class Session:
    """One conversation. The back end keeps it; the model itself remembers nothing."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    participant_code: str = ""  # for example P03 in a user study: never a name
    messages: list = field(default_factory=list)  # the conversation so far, in order
    cv_text: str = ""


# Every open conversation, by id. Held in memory: restarting the back end clears them.
SESSIONS: dict[str, Session] = {}


def new_session(participant_code: str = "") -> Session:
    session = Session(participant_code=participant_code.strip()[:20])
    SESSIONS[session.id] = session
    logs.record(session, "session_started", {})
    return session


def messages_for_model(session: Session) -> list:
    """The messages sent on the next call: instructions first, then the conversation.

    Each one is a LangChain message. The kind of message says who is speaking:
    a SystemMessage is your instructions, a HumanMessage is the person, and an
    AIMessage (what the model returns) is the model.
    """
    out = [SystemMessage(prompts.SYSTEM_PROMPT)]
    if session.cv_text:
        # Only your own instructions go in as a SystemMessage. A CV is text from
        # outside, and it could contain anything, so it goes in as a HumanMessage.
        out.append(HumanMessage(prompts.cv_context(session.cv_text)))
    return out + session.messages


def _event(session: Session, events: list, kind: str, **details) -> None:
    """Note something that happened, for the page and for the log."""
    events.append({"type": kind, **details})
    logs.record(session, kind, details)


def _result(session: Session, events: list, reply: str) -> dict:
    return {
        "session_id": session.id,
        "reply": reply,
        "events": events,
        "pending_approval": pending_request(session),
    }


def handle_message(session: Session, text: str) -> dict:
    """The person has sent a message. Run one turn."""
    events: list = []
    session.messages.append(HumanMessage(text))
    _event(session, events, "user_message", text=text)

    model = llm.chat_model()
    try:
        reply = model.invoke(messages_for_model(session))
    except Exception as error:
        raise llm.ModelError(llm.explain(error)) from error
    session.messages.append(reply)
    _event(session, events, "model_call", step=1, **llm.usage(reply))

    words = llm.text(reply)
    _event(session, events, "reply", text=words)
    return _result(session, events, words)


def take_back(session: Session) -> bool:
    """Take the person's last message out of the conversation, if the model never
    answered it. Returns True if a message was taken back.

    Used when the model could not be reached: trying again then does not send
    the same message twice.
    """
    if session.messages and isinstance(session.messages[-1], HumanMessage):
        session.messages.pop()
        return True
    return False


def pending_request(session: Session) -> dict | None:
    """The action waiting for a yes or no, or None if nothing is waiting.
    Nothing can wait yet: the agent learns to ask before it acts in week 5."""
    return None


def handle_approval(session: Session, approved: bool) -> dict:
    """The person has said yes or no to a waiting action. (From week 5.)"""
    raise ValueError("There is nothing waiting for approval.")
