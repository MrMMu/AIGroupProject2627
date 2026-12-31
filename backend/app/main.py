"""The web server: the door between the web page and the agent.

The web page (front end) can only reach the agent through the addresses below.
Each one takes some JSON, calls a function in agent.py, and sends JSON back.

    GET  /api/health                 is the back end running, and which model is in use?
    POST /api/session                start a new conversation
    POST /api/chat                   send a message, get the agent's reply
    POST /api/approval               say yes or no to a waiting action
    POST /api/cv                     upload a CV for this conversation
    GET  /api/session/{id}/messages  the messages that would be sent to the model next

Start it from the backend folder with:   uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs to try each address by hand.
"""
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from langchain_core.messages import convert_to_openai_messages
from pydantic import BaseModel, Field

from . import agent, config, cv, llm, logs

app = FastAPI(title="CSY2088 career agent: back end")

# The names and addresses by which this computer talks to itself.
# ("testserver" and "testclient" are what the tests use.)
LOCAL_NAMES = {"localhost", "127.0.0.1", "[::1]", "testserver"}
LOCAL_ADDRESSES = {"127.0.0.1", "::1", "::ffff:127.0.0.1", "testclient"}


def _from_this_computer(request: Request) -> bool:
    # 1. The request must have been addressed to this computer by a local name.
    host = request.headers.get("host", "").lower()
    name = host[: host.index("]") + 1] if host.startswith("[") and "]" in host else host.split(":")[0]
    if name not in LOCAL_NAMES:
        return False
    # 2. Whoever sent it must be on this computer. The page's proxy passes on the
    #    address of whoever connected to IT in the X-Forwarded-For header (see
    #    frontend/vite.config.js), and the web server uses that as the client address.
    if request.client and request.client.host not in LOCAL_ADDRESSES:
        return False
    # 3. The same header, checked directly, in case the web server is started differently.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and forwarded.split(",")[-1].strip() not in LOCAL_ADDRESSES:
        return False
    # A request relayed by something else on this computer (a tunnel, a forwarding
    # tool, some browser extensions) carries a non-local address and is refused too.
    # That is deliberate: the back end cannot tell it from a stranger.
    return True


@app.middleware("http")
async def this_computer_only(request: Request, call_next):
    """Refuse requests that did not come from this computer.

    There is no login on these addresses, so anyone who can reach them can use
    the agent and spend the key's budget. Normally only this computer can. This
    check catches the usual accident, which is starting the page or the back end
    with --host so that a phone can open it. It is a safety net, not a login:
    the real protection is to stay on localhost.
    """
    if not config.ALLOW_REMOTE and not _from_this_computer(request):
        return JSONResponse(
            status_code=403,
            content={
                "detail": "This back end only answers the computer it runs on. "
                "Open the page on that computer, at http://localhost:5173. See docs/SETUP.md."
            },
        )
    return await call_next(request)


class NewSession(BaseModel):
    participant_code: str = Field(default="", max_length=20)


class ChatMessage(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=8000)


class ApprovalDecision(BaseModel):
    session_id: str
    approved: bool


def _session(session_id: str) -> agent.Session:
    session = agent.SESSIONS.get(session_id)
    if session is None:
        # Happens when the back end was restarted: conversations are held in memory.
        raise HTTPException(status_code=404, detail="That conversation no longer exists. Start a new one.")
    return session


@app.get("/api/health")
def health() -> dict:
    # "tools" lists what the agent can do besides talk. Nothing yet: the first tool arrives in week 3.
    return {"status": "ok", **llm.describe(), "tools": []}


@app.post("/api/session")
def start_session(body: NewSession) -> dict:
    session = agent.new_session(body.participant_code)
    return {"session_id": session.id}


@app.post("/api/chat")
def chat(body: ChatMessage) -> dict:
    session = _session(body.session_id)
    if not body.message.strip():
        raise HTTPException(status_code=422, detail="The message is empty.")
    try:
        return agent.handle_message(session, body.message.strip())
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except llm.ModelError as error:
        # If the model failed on the first call of the turn, the message is the last
        # thing in the conversation: take it back, so that trying again does not send
        # it twice. If it failed later, after a tool had run, the message and the tool
        # results stay, and the person can simply ask again.
        detail = str(error)
        if agent.take_back(session):
            detail += " Your last message was not kept: send it again."
        logs.record(session, "error", {"message": str(error)})
        raise HTTPException(status_code=502, detail=detail) from error


@app.post("/api/approval")
def approval(body: ApprovalDecision) -> dict:
    session = _session(body.session_id)
    try:
        return agent.handle_approval(session, body.approved)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except llm.ModelError as error:
        logs.record(session, "error", {"message": str(error)})
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.post("/api/cv")
def upload_cv(session_id: str = Form(...), file: UploadFile = File(...)) -> dict:
    session = _session(session_id)
    # Read one byte more than the limit: enough to know the file is too large
    # without holding all of a huge file in memory.
    data = file.file.read(config.MAX_CV_BYTES + 1)
    try:
        text = cv.extract_text(file.filename or "", data)
    except cv.CvError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    session.cv_text = text
    # The log records that a CV was added and how long it is, not what it says.
    logs.record(session, "cv_uploaded", {"characters": len(text)})
    return {"characters": len(text), "preview": text[:300]}


@app.get("/api/session/{session_id}/messages")
def what_the_model_sees(session_id: str) -> dict:
    """For learning and debugging: the messages the next call would send, and
    whether an action is waiting for a yes or no. The messages are LangChain
    objects in the back end: here they are turned into plain role and content
    pairs, which is also the form in which they travel to the model."""
    session = _session(session_id)
    return {
        "messages": convert_to_openai_messages(agent.messages_for_model(session)),
        "pending_approval": agent.pending_request(session),
    }
