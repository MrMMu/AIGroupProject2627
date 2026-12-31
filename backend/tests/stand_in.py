"""A tiny stand-in for a model provider, for tests. It costs nothing.

It speaks the protocol that OpenAI's service speaks (and that many other
providers and local model servers copy), but it answers with the practice
model. Pointing the back end at it with a made-up key sends every request and
every reply the way they would travel to a real service, through the real
client library, without spending anything.

The tests in test_real_client.py start it for themselves. You can also run it
by hand, from the top folder of the project:

    python backend/tests/stand_in.py 8100

and then, in .env:   OPENAI_API_KEY=any-word   OPENAI_BASE_URL=http://127.0.0.1:8100/v1

This proves the plumbing. It does not prove that a real model behaves well:
only testing with your own key does that.
"""
import asyncio
import json
import re
import socket
import sys
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from langchain_core.messages import AIMessage, SystemMessage, convert_to_messages

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import practice_model  # noqa: E402

stand_in = FastAPI()
seen_requests: list = []  # every request received, for the tests to look at
# A test can put text here to be sent as the next reply's content, whatever was asked:
# say_next.append("not what you asked for"). Used to see what the back end does with a bad answer.
say_next: list = []

WRONG_KEY = "sk-wrong-key-1234"
# A key that does not look like one of OpenAI's, which this stand-in quotes in full in its error.
QUOTED_KEY = "team-key-quoted-in-full-5678"
# A model (chat or embedding) of this name takes SLOW_SECONDS to answer: for testing the time limit.
SLOW_MODEL, SLOW_SECONDS = "slow-model", 1.0


def _refuse(status: int, message: str, code: str | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"message": message, "type": "invalid_request_error", "code": code}})


def _wrong_key(request: Request):
    if request.headers.get("authorization") == f"Bearer {WRONG_KEY}":
        # The real service quotes part of the key in this message.
        return _refuse(401, "Incorrect API key provided: sk-wrong******1234.", "invalid_api_key")
    if request.headers.get("authorization") == f"Bearer {QUOTED_KEY}":
        return _refuse(401, f"Incorrect API key provided: {QUOTED_KEY}.", "invalid_api_key")
    return None


def _as_sent(reply) -> dict:
    """A reply from the practice model, in the form the service sends it."""
    message = {"role": "assistant", "content": practice_model.text_of(reply) or None}  # null when the model asks for a tool
    if reply.tool_calls:
        message["tool_calls"] = [
            {"id": call["id"], "type": "function", "function": {"name": call["name"], "arguments": json.dumps(call["args"])}}
            for call in reply.tool_calls
        ]
    return message


def _usage(reply) -> dict:
    counts = reply.usage_metadata
    return {"prompt_tokens": counts["input_tokens"], "completion_tokens": counts["output_tokens"], "total_tokens": counts["total_tokens"]}


@stand_in.post("/v1/chat/completions")
async def completions(request: Request):
    body = await request.json()
    seen_requests.append({"body": body, "authorization": request.headers.get("authorization")})
    refused = _wrong_key(request)
    if refused:
        return refused
    if body.get("model") == "no-such-model":
        return _refuse(404, "The model `no-such-model` does not exist.", "model_not_found")
    if body.get("model") == SLOW_MODEL:
        await asyncio.sleep(SLOW_SECONDS)

    sent = [{**message, "content": message.get("content") or ""} for message in body["messages"]]
    try:
        messages = convert_to_messages(sent)
        model = practice_model.PracticeChatModel().bind_tools(body.get("tools") or [])
        wanted = body.get("response_format") or {}
        if wanted.get("type") == "json_schema":
            # Structured output: the reply must be JSON that fits the schema that was sent.
            practice_model.check_request(messages, model.tools)
            said = "\n".join(practice_model.text_of(m) for m in messages if not isinstance(m, SystemMessage))
            filled = practice_model.fill(wanted["json_schema"]["schema"], said)
            reply = model._count(messages, AIMessage(content=json.dumps(filled)))
        elif wanted.get("type") == "json_object":
            # JSON mode: any JSON object will do, but the messages must mention JSON.
            practice_model.check_request(messages, model.tools)
            reply = model._count(messages, AIMessage(content=practice_model.json_mode_reply(messages)))
        else:
            reply = model.invoke(messages)
    except practice_model.Rejected as error:
        return _refuse(400, str(error))

    base = {"id": "chatcmpl-test", "created": int(time.time()), "model": body["model"]}
    if sent[-1]["content"] == "please decline this":
        message = {"role": "assistant", "content": None, "refusal": "I cannot help with that."}
    elif say_next:
        message = {"role": "assistant", "content": say_next.pop(0)}
    else:
        message = _as_sent(reply)

    if not body.get("stream"):
        return {
            **base,
            "object": "chat.completion",
            "choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if message.get("tool_calls") else "stop"}],
            "usage": _usage(reply),
        }

    # Streaming: the same reply in pieces, each on a line that begins "data: ".
    def pieces():
        def line(choices, **more):
            return "data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": choices, **more}) + "\n\n"

        if message.get("tool_calls"):
            calls = [{"index": index, **call} for index, call in enumerate(message["tool_calls"])]
            yield line([{"index": 0, "delta": {"role": "assistant", "content": None, "tool_calls": calls}, "finish_reason": None}])
        elif message.get("refusal"):
            yield line([{"index": 0, "delta": {"role": "assistant", "refusal": message["refusal"]}, "finish_reason": None}])
        else:
            for word in re.findall(r"\S+\s*", message["content"] or ""):
                yield line([{"index": 0, "delta": {"role": "assistant", "content": word}, "finish_reason": None}])
        yield line([{"index": 0, "delta": {}, "finish_reason": "tool_calls" if message.get("tool_calls") else "stop"}])
        if (body.get("stream_options") or {}).get("include_usage"):
            yield line([], usage=_usage(reply))
        yield "data: [DONE]\n\n"

    return StreamingResponse(pieces(), media_type="text/event-stream")


@stand_in.post("/v1/embeddings")
async def embeddings(request: Request):
    body = await request.json()
    seen_requests.append({"body": body, "authorization": request.headers.get("authorization")})
    refused = _wrong_key(request)
    if refused:
        return refused
    if body["model"] == "no-such-embedding-model":
        return _refuse(404, "The model `no-such-embedding-model` does not exist.", "model_not_found")
    if body["model"] == SLOW_MODEL:
        await asyncio.sleep(SLOW_SECONDS)
    texts = body["input"] if isinstance(body["input"], list) else [body["input"]]
    if not all(isinstance(text, str) for text in texts):
        # Token numbers in place of text: only OpenAI's own servers understand those.
        return _refuse(400, "This server needs the texts themselves, not token numbers.")
    vectors = practice_model.PracticeEmbeddings().embed_documents(texts)
    return {
        "object": "list",
        "data": [{"object": "embedding", "index": index, "embedding": vector} for index, vector in enumerate(vectors)],
        "model": body["model"],
        "usage": {"prompt_tokens": sum(len(text) // 4 + 1 for text in texts), "total_tokens": 0},
    }


def free_port() -> int:
    """A port on this computer that nothing is using."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def start(port: int | None = None):
    """Start the stand-in on this computer, in the background. Returns (server, thread, port).
    Stop it with:  server.should_exit = True;  thread.join(timeout=5)"""
    port = port or free_port()
    server = uvicorn.Server(uvicorn.Config(stand_in, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started, "the stand-in server did not start"
    return server, thread, port


if __name__ == "__main__":
    chosen = int(sys.argv[1]) if len(sys.argv) > 1 else 8100
    print(f"Stand-in provider on http://127.0.0.1:{chosen}/v1  (the practice model answers; stop with Ctrl+C)")
    uvicorn.run(stand_in, host="127.0.0.1", port=chosen, log_level="warning")
