"""A practice model that needs no key and costs nothing.

It is NOT a language model. It follows a few fixed rules, so that you can run the
whole project, watch your code work and test your own tools before you have a
key, or after your credit runs out. To LangChain it looks like any other chat
model: it has invoke, stream, bind_tools and with_structured_output.

What PracticeChatModel does, in this order:
  1. If your whole message is  /tool NAME {"argument": "value"}  it asks for that
     tool with those arguments. Use this to try out the tools you write yourself.
     Join several with "then" to have them asked for one after another, each in
     its own step:    /tool search_jobs {"query": "sql"} then /tool get_job {"job_id": "J001"}
     Join several with "and" to have them asked for in one reply:
                      /tool get_todays_date and /tool show_shortlist
  2. If your message asks it to save, note or remember something, and it has been
     given a tool called save_note, it asks for that tool.
  3. If your message mentions the date or today, and it has been given a tool called
     get_todays_date, it asks for that tool.
  4. After a tool has run, it reports what the tools returned in this turn.
  5. If your message holds a part that begins "Context:" and a part that begins
     "Question:", it quotes the sentence of the context that shares most words with
     the question. (This is what a retrieval chain sends: see week 4.)
  6. Otherwise it quotes the first line of its instructions and what you said, so
     that you can see where your instructions go.

Asked for structured output (with_structured_output), it fills in the class you give
it by rule: "skills" holds the words of your text that are on a short list of
well-known skills, "summary" says who made it, and every other field is left empty.
It understands nothing. The rules for particular fields are in FIELD_RULES.

Two of those rules are for week 7, where a search of the guidance documents is
planned and checked by the model. "queries" holds search queries for the question
in your text: the question cut where it says "and", "also", ";" or "?". "relevant"
holds the numbers of the passages in your text that share at least two words with
the question. Both count words. Neither knows what a word means.

It also refuses mistakes that a real provider refuses, so that you meet them now
and not on the day you add your key:
  * a conversation in which a tool request was never answered;
  * a tool result that no tool request asked for;
  * a tool whose name or arguments are not in the form a provider accepts;
  * two tools with the same name;
  * in the notebooks only: JSON mode when none of your messages mentions JSON.

PracticeEmbeddings stands in for an embedding model (week 4). It counts words.

How all of this differs from a real model is listed in the README. Read that list.
"""
import hashlib
import json
import math
import re
import time
import uuid
from typing import Any, Iterator

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage, ToolMessage, convert_to_messages
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.prompt_values import PromptValue
from langchain_core.runnables import RunnableLambda
from langchain_core.utils.function_calling import convert_to_openai_tool


class Rejected(Exception):
    """The practice model refusing a request, in the way a real provider would."""


# ----------------------------------------------------------------- what it refuses
def check_request(messages: list, tools: list) -> None:
    """Refuse what a real provider would refuse."""
    # 1. Every tool request must be answered before anything else is said.
    waiting: set = set()
    for message in messages:
        if isinstance(message, ToolMessage):
            if message.tool_call_id not in waiting:
                raise Rejected(
                    "The practice model rejected the conversation, as a real provider would: "
                    "it contains a tool result that no tool request asked for."
                )
            waiting.discard(message.tool_call_id)
            continue
        if waiting:
            break
        if isinstance(message, AIMessage):
            waiting = {call.get("id") for call in message.tool_calls}
    if waiting:
        raise Rejected(
            "The practice model rejected the conversation, as a real provider would: "
            f"{len(waiting)} tool request(s) from the model were never answered with a tool result. "
            "Every tool request must be followed by a tool message (a ToolMessage) with the same id."
        )
    # 2. Tool descriptions must be in the form providers accept, and each name used once.
    seen = set()
    for spec in tools:
        function = spec.get("function", {})
        name = function.get("name", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(name)):
            raise Rejected(
                f"The practice model rejected the tool '{name}', as a real provider would: a tool name "
                "may only contain letters, digits, underscores and hyphens, and at most 64 of them."
            )
        if name in seen:
            raise Rejected(
                f"The practice model rejected the tools, as a real provider would: two of them are called '{name}'. "
                "Give each tool its own name."
            )
        seen.add(name)
        parameters = function.get("parameters")
        if not isinstance(parameters, dict) or parameters.get("type") != "object":
            raise Rejected(
                f"The practice model rejected the tool '{name}', as a real provider would: its "
                'arguments must be described by a JSON Schema object that starts {"type": "object", ...}.'
            )


# ----------------------------------------------------------------- small helpers
def text_of(message) -> str:
    """The words of a message. (Content can also be a list of parts: only the text parts count.)"""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text")


def count_tokens(messages: list, tools: list) -> int:
    """A rough count: about one token for every four characters. The tool descriptions
    are sent on every call too, so they are counted as well."""
    characters = sum(len(text_of(message)) for message in messages)
    characters += sum(len(json.dumps(message.tool_calls)) for message in messages if isinstance(message, AIMessage) and message.tool_calls)
    if tools:
        characters += len(json.dumps(tools))
    return characters // 4 + 1


# Very common words that say nothing about what a text is about.
COMMON_WORDS = set(
    "a an and are as at be but by can do does for from how i if in is it me my of on or should so "
    "that the their them there this to was we what when where which who will with you your".split()
)


def words_of(text: str) -> list:
    """The words of a text in small letters, without the very common ones."""
    return [word for word in re.findall(r"[a-z0-9+#]+", str(text).lower()) if word not in COMMON_WORDS]


# ----------------------------------------------------------------- rule 1: /tool
TOOL_HELP = (
    "[practice model] The arguments after the tool name must be a valid JSON object, "
    'for example: /tool save_note {"text": "hello"}  '
    "Join several commands with the word then (one after another) or the word and (in one reply)."
)


def read_commands(said: str):
    """Read a message made of /tool commands.

    Returns None if the message is not one, a piece of text if it is one with a mistake
    in it, and otherwise a list of steps, each a list of {"name", "args"} to ask for in
    one reply.
    """
    if not re.match(r"^/tool(\s|$)", said):
        return None
    steps, rest, joined = [[]], said, "then"
    while True:
        found = re.match(r"^/tool\s+([A-Za-z0-9_-]+)\s*", rest)
        if not found:
            return TOOL_HELP
        name, rest, arguments = found.group(1), rest[found.end():], {}
        if rest.startswith("{"):
            try:
                arguments, end = json.JSONDecoder().raw_decode(rest)
            except (json.JSONDecodeError, RecursionError):
                return TOOL_HELP
            rest = rest[end:].lstrip()
        if not isinstance(arguments, dict):
            return TOOL_HELP
        if joined == "and":
            steps[-1].append({"name": name, "args": arguments})
        else:
            steps.append([{"name": name, "args": arguments}])
        if not rest:
            return steps[1:]
        joiner = re.match(r"^(then|and)\s+", rest)
        if not joiner:
            return TOOL_HELP
        joined, rest = joiner.group(1), rest[joiner.end():]


def request(calls: list) -> AIMessage:
    """A reply that asks for tools and says nothing."""
    return AIMessage(
        content="",
        tool_calls=[{"name": call["name"], "args": call["args"], "id": "call_" + uuid.uuid4().hex[:12]} for call in calls],
    )


# ----------------------------------------------------------------- rule 5: context and question
def answer_from_context(said: str):
    """If the message holds a context and a question, quote the sentence of the context
    that shares most words with the question. None if it holds no such parts."""
    found = re.search(
        r"(?is)\bcontext\b[^:\n]{0,40}:\s*(.*?)\n\s*(?:user |the )?question\s*:\s*(.*?)(?:\n\s*answer\s*:?\s*)?$", said
    )
    if not found:
        return None
    context, question = found.group(1).strip(), found.group(2).strip()
    asked = set(words_of(question))
    sentences = [s.strip(" -*\n") for s in re.split(r"(?<=[.!?])\s+|\n+", context) if s.strip(" -*\n")]
    # A line that is only a label in square brackets, such as [writing-a-cv.md], is not a sentence.
    sentences = [s for s in sentences if not re.fullmatch(r"\[[^\]]*\]", s)]
    best = max(sentences, key=lambda sentence: len(asked & set(words_of(sentence))), default="")
    if not best or not asked & set(words_of(best)):
        return (
            "[practice model] Nothing in the context I was given shares a word with the question, "
            "so I cannot answer from it. (I only count words: a real model reads what they mean.)"
        )
    return f'[practice model] The sentence of the context that shares most words with the question: "{best}"'


# ----------------------------------------------------------------- structured output
KNOWN_SKILLS = [
    "Python", "SQL", "Excel", "pandas", "PyTorch", "scikit-learn", "Git", "JavaScript", "React",
    "Power BI", "Linux", "OpenCV", "NumPy", "statistics", "machine learning", "teamwork",
    "presenting", "customer service", "managing people",
]


def skills_in(text: str) -> list:
    """The words of the text that are on the short list of well-known skills."""
    return [skill for skill in KNOWN_SKILLS if re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", text, re.I)]


# ---- week 7: planning a search and checking what it found, by counting words
def _question_in(text: str) -> str:
    """The question in a text: what follows "Question:" on its line, or the whole text."""
    found = re.search(r"(?im)^\s*question\s*:\s*(.+)$", text)
    return (found.group(1) if found else text).strip()


def queries_for(text: str) -> list:
    """Search queries for the question in the text, three at most.

    The question is cut where it says "and", "also", ";" or "?", so that a question
    in two parts gives two queries. If the text also has a line that begins "Tried:"
    (queries that found nothing useful), the answer is the question's words one at a
    time, longest first. That is all the practice model can do in place of thinking
    of other words that mean the same thing, which is what a real model does.
    """
    question = _question_in(text)
    if re.search(r"(?im)^\s*tried\s*:", text):
        words = sorted(dict.fromkeys(words_of(question)), key=len, reverse=True)
        return words[:3]
    parts = [part.strip(" ,.:") for part in re.split(r"[?;]|\b(?:and|also)\b", question, flags=re.IGNORECASE)]
    return [part for part in parts if words_of(part)][:3] or [question]


def relevant_passages(text: str) -> list:
    """The numbers of the passages in the text that share at least two words with the
    question (or its only word, if it has one). A passage is whatever follows a line
    that begins with its number in square brackets: [1], [2] and so on."""
    asked = set(words_of(_question_in(text)))
    needed = min(2, len(asked))
    passages = re.findall(r"(?ms)^\[(\d+)\](.*?)(?=^\[\d+\]|\Z)", text)
    return [int(number) for number, passage in passages if needed and len(asked & set(words_of(passage))) >= needed]


# The fields the practice model fills in by a rule of its own. Each rule is given the
# text of the conversation (without your instructions) and returns the field's value.
# Any other field is left empty. To add a rule for a field of your own, add a line here.
FIELD_RULES = {
    "summary": lambda text: "Made by the practice model from a fixed word list. Use a real model for real results.",
    "skills": skills_in,
    "queries": queries_for,  # week 7
    "relevant": relevant_passages,  # week 7
}


def fill(schema: dict, text: str, definitions: dict | None = None):
    """A value that fits a JSON Schema, made by rule: see FIELD_RULES. Everything else is empty."""
    definitions = definitions if definitions is not None else schema.get("$defs", {})
    if "$ref" in schema:
        return fill(definitions[schema["$ref"].split("/")[-1]], text, definitions)
    if "anyOf" in schema:  # "this or nothing": nothing if that is allowed
        options = schema["anyOf"]
        return None if any(option.get("type") == "null" for option in options) else fill(options[0], text, definitions)
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        return {
            name: FIELD_RULES[name](text) if name in FIELD_RULES else fill(part, text, definitions)
            for name, part in schema.get("properties", {}).items()
        }
    return {"string": "", "integer": 0, "number": 0.0, "boolean": False, "array": []}.get(kind)


# JSON mode is what the plain openai library offers in place of with_structured_output:
# response_format={"type": "json_object"}. No class says which fields are wanted, so the
# practice model answers with the fields of a CV profile. Notebook 2 uses it.
PROFILE_SHAPE = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "skills": {"type": "array"},
        "experience": {"type": "array"},
        "education": {"type": "array"},
        "gaps": {"type": "array"},
    },
}


def json_mode_reply(messages: list) -> str:
    """The text of a reply in JSON mode. Refuses what a real provider refuses in that mode."""
    if not any("json" in text_of(message).lower() for message in messages):
        raise Rejected(
            "The practice model rejected the request, as a real provider would: in JSON mode "
            "your messages must contain the word JSON and describe the object you want."
        )
    text = "\n".join(text_of(message) for message in messages if not isinstance(message, SystemMessage))
    return json.dumps(fill(PROFILE_SHAPE, text))


def as_messages(value) -> list:
    """Whatever a model can be called with (text, a prompt's output, a list of messages), as messages."""
    if isinstance(value, PromptValue):
        return value.to_messages()
    if isinstance(value, str):
        return [HumanMessage(content=value)]
    return convert_to_messages(value)


# ----------------------------------------------------------------- the model
# When a reply is streamed, how many seconds the practice model waits between one word and
# the next. A real model takes time to write. This one would be finished at once, and you
# would never see a reply arrive a piece at a time. Set it to 0 to have no wait.
STREAM_PAUSE = 0.03


class PracticeChatModel(BaseChatModel):
    """A chat model that follows the fixed rules at the top of this file."""

    tools: list = []  # the tools it has been given, as a provider would be sent them

    @property
    def _llm_type(self) -> str:
        return "practice-model"

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):
        """A copy of this model that knows about these tools."""
        return self.model_copy(update={"tools": [convert_to_openai_tool(tool) for tool in tools]})

    def with_structured_output(self, schema, *, include_raw: bool = False, **kwargs):
        """Something you can invoke that returns an object of the class `schema` (a Pydantic
        class), filled in by rule. A dictionary that is a JSON Schema gives a dictionary."""

        def build(value):
            messages = as_messages(value)
            check_request(messages, self.tools)
            text = "\n".join(text_of(message) for message in messages if not isinstance(message, SystemMessage))
            if isinstance(schema, dict):
                parsed = fill(schema.get("parameters", schema), text)
            elif hasattr(schema, "model_json_schema"):
                parsed = schema.model_validate(fill(schema.model_json_schema(), text))
            else:
                raise Rejected("The practice model can only fill in a Pydantic class or a JSON Schema.")
            if not include_raw:
                return parsed
            raw = AIMessage(content=json.dumps(parsed if isinstance(parsed, dict) else parsed.model_dump()))
            return {"raw": self._count(messages, raw), "parsed": parsed, "parsing_error": None}

        return RunnableLambda(build)

    # ---- the rules
    def reply_to(self, messages: list) -> AIMessage:
        """The reply to a conversation, by the rules at the top of this file."""
        check_request(messages, self.tools)
        available = {tool["function"]["name"] for tool in self.tools}
        system = next((text_of(m) for m in messages if isinstance(m, SystemMessage)), "")
        # This turn: everything from the person's last message on.
        start = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=None)
        turn = messages[start:] if start is not None else messages
        said = text_of(messages[start]).strip() if start is not None else ""
        steps = read_commands(said)

        if messages and isinstance(messages[-1], ToolMessage):
            asked = sum(1 for m in turn if isinstance(m, AIMessage) and m.tool_calls)
            if isinstance(steps, list) and asked < len(steps):
                return request(steps[asked])  # the next step of a message that held several
            results = [text_of(m) for m in turn if isinstance(m, ToolMessage)]
            return AIMessage(content="[practice model] The tool returned: " + " | ".join(results))
        if isinstance(steps, str):
            return AIMessage(content=steps)
        if isinstance(steps, list):
            return request(steps[0])
        if "save_note" in available and re.search(r"\b(save|note|remember)\b", said.lower()):
            return request([{"name": "save_note", "args": {"text": said}}])
        if "get_todays_date" in available and re.search(r"\b(date|today)\b", said.lower()):
            return request([{"name": "get_todays_date", "args": {}}])
        from_context = answer_from_context(said)
        if from_context:
            return AIMessage(content=from_context)

        first_line = system.strip().splitlines()[0] if system.strip() else "(no instructions)"
        hints = [
            hint
            for name, hint in (("get_todays_date", "asking what today's date is"), ("save_note", "asking me to save a note"))
            if name in available
        ]
        return AIMessage(
            content=(
                "[practice model] I am not a real language model, so I cannot answer properly. "
                f'My instructions begin: "{first_line[:120]}" '
                f'You said: "{said[:200]}" '
                f"I was sent {len(messages)} message{'' if len(messages) == 1 else 's'} in this call."
                + (f" Try {' or '.join(hints)}." if hints else "")
            )
        )

    def _count(self, messages: list, reply: AIMessage) -> AIMessage:
        """Add rough token counts to a reply, so that cost reports have numbers to work with."""
        sent = count_tokens(messages, self.tools)
        written = (len(text_of(reply)) + (len(json.dumps(reply.tool_calls)) if reply.tool_calls else 0)) // 4 + 1
        reply.usage_metadata = {"input_tokens": sent, "output_tokens": written, "total_tokens": sent + written}
        return reply

    # ---- what LangChain calls
    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        reply = self._count(messages, self.reply_to(messages))
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs) -> Iterator[ChatGenerationChunk]:
        """The same reply, a piece at a time: word by word, or a tool request in one piece.
        Between the pieces it waits for STREAM_PAUSE seconds, so that a person can watch."""
        reply = self._count(messages, self.reply_to(messages))
        if reply.tool_calls:
            pieces = [
                AIMessageChunk(
                    content="",
                    tool_call_chunks=[
                        {"name": call["name"], "args": json.dumps(call["args"]), "id": call["id"], "index": index}
                        for index, call in enumerate(reply.tool_calls)
                    ],
                )
            ]
        else:
            pieces = [AIMessageChunk(content=part) for part in re.findall(r"\S+\s*", text_of(reply))] or [AIMessageChunk(content="")]
        pieces[-1].usage_metadata = reply.usage_metadata  # the counts arrive with the last piece
        for position, piece in enumerate(pieces):
            if position and STREAM_PAUSE:
                time.sleep(STREAM_PAUSE)
            yield ChatGenerationChunk(message=piece)

    @property
    def _identifying_params(self) -> dict[str, Any]:
        return {"model": "practice model"}


# ----------------------------------------------------------------- the embeddings
# How many numbers are in each practice vector. Large, so that two different words
# rarely share a slot (see PracticeEmbeddings below).
EMBEDDING_SIZE = 16384


def _slot(word: str) -> int:
    """The position in the vector that counts this word: the same on every machine and every run."""
    # The last position is kept back for a text with no words to count (see embed_documents).
    return int.from_bytes(hashlib.blake2b(word.encode("utf-8"), digest_size=8).digest(), "big") % (EMBEDDING_SIZE - 1)


class PracticeEmbeddings(Embeddings):
    """A stand-in for an embedding model: it counts words and knows nothing about meaning.

    Each text becomes a list of EMBEDDING_SIZE numbers. Every word is given a slot in the
    list (always the same slot for the same word), and the number in a slot is how often
    the words of that slot appear in the text. The list is then scaled to length 1, as a
    real embedding is. So two texts are "close" only if they share words: "CV" and
    "resume" are as far apart as "CV" and "banana". A real embedding model places texts
    by what they mean. Two different words can also land in the same slot, by chance.
    """

    def embed_documents(self, texts: list) -> list:
        vectors = []
        for text in texts:
            vector = [0.0] * EMBEDDING_SIZE
            for word in words_of(text):
                vector[_slot(word)] += 1.0
            if not any(vector):
                # Nothing to count (an empty text, or only very common words). A real model never
                # answers with all zeros, and a store cannot compare zeros with anything, so the
                # text is given the one position that no word uses: it is then close to nothing.
                vector[-1] = 1.0
            length = math.sqrt(sum(value * value for value in vector))
            vectors.append([value / length for value in vector])
        return vectors

    def embed_query(self, text: str) -> list:
        return self.embed_documents([text])[0]
