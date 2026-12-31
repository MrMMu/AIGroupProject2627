"""Where the model comes from: chat_model() and embeddings().

Both return LangChain objects. LangChain is a library that gives every model
provider the same face, so the rest of the back end does not care which model
answers:

    model = chat_model()
    reply = model.invoke(messages)      # messages in, one message out

With a key in .env the model is ChatOpenAI (it calls your provider). Without one
it is the practice model in practice_model.py, which needs no key and costs nothing.

embeddings() does the same for the model that turns text into lists of numbers,
so that texts can be compared by meaning. It is used from week 4.
"""
import re

from . import config, practice_model


class ModelError(Exception):
    """Raised when the model cannot be called. The message is safe to show on the page."""


# The objects made so far, by the settings they were made from. A model is made once
# and used for every call; change a setting and a new one is made.
_made: dict = {}


def _settings() -> tuple:
    return (
        config.MODEL_PROVIDER,
        config.MODEL,
        config.REASONING_EFFORT,
        config.EMBEDDING_MODEL,
        config.OPENAI_API_KEY,
        config.OPENAI_BASE_URL,
        config.MODEL_TIMEOUT,
    )


def _check_settings() -> None:
    if config.MODEL_PROVIDER not in ("openai", "mock"):
        raise ModelError(f"MODEL_PROVIDER is '{config.MODEL_PROVIDER}'. Use auto, openai or mock.")
    if config.MODEL_PROVIDER == "openai" and not config.OPENAI_API_KEY:
        raise ModelError(
            "No model key found. Add OPENAI_API_KEY to your .env file, "
            "or set MODEL_PROVIDER=mock to use the practice model."
        )


def chat_model():
    """The chat model in use: a LangChain chat model, made once."""
    _check_settings()
    made_from = ("chat", *_settings())
    if made_from not in _made:
        if config.MODEL_PROVIDER == "mock":
            _made[made_from] = practice_model.PracticeChatModel()
        else:
            from langchain_openai import ChatOpenAI

            # Without a timeout a stalled provider would leave the page waiting for ten minutes.
            # max_retries=0: one attempt, so the time limit means what it says.
            settings = {"model": config.MODEL, "api_key": config.OPENAI_API_KEY, "timeout": config.MODEL_TIMEOUT, "max_retries": 0}
            if config.OPENAI_BASE_URL:
                settings["base_url"] = config.OPENAI_BASE_URL
            elif config.REASONING_EFFORT:
                settings["reasoning_effort"] = config.REASONING_EFFORT  # OpenAI's own setting: nobody else is sent it
            # There are two ways to call OpenAI's models. Always use Chat Completions, which the notebooks use
            # too, and which other providers and model servers copy.
            settings["use_responses_api"] = False
            _made[made_from] = ChatOpenAI(**settings)
    return _made[made_from]


def uses_practice_embeddings() -> bool:
    """True when embeddings() makes word-count vectors and calls no provider."""
    return config.MODEL_PROVIDER == "mock" or config.EMBEDDING_MODEL.lower() == "mock"


def embeddings():
    """The embedding model in use: a LangChain embeddings object, made once.

    It has two methods: embed_documents(texts) gives one list of numbers for each text,
    and embed_query(text) gives one list for one text. Texts about the same thing get
    lists that point in nearly the same direction, which is what lets you search by
    meaning (week 4).

    With the practice model the numbers are word counts and nothing more. With a real
    model the texts are SENT TO THE PROVIDER, so do not embed anything you would not
    send in a message.
    """
    if uses_practice_embeddings():
        made_from = ("practice embeddings",)
        if made_from not in _made:
            _made[made_from] = practice_model.PracticeEmbeddings()
        return _made[made_from]
    _check_settings()
    made_from = ("embeddings", *_settings())
    if made_from not in _made:
        from langchain_openai import OpenAIEmbeddings

        settings = {
            "model": config.EMBEDDING_MODEL,
            "api_key": config.OPENAI_API_KEY,
            "timeout": config.MODEL_TIMEOUT,
            "max_retries": 0,
            # A provider limits how many texts one request may carry. This is well inside the limit.
            "chunk_size": 100,
            # Send the text itself. (Left on, the library sends token numbers, which only OpenAI's
            # own servers understand: a model server on your own machine would not.)
            "check_embedding_ctx_length": False,
        }
        if config.OPENAI_BASE_URL:
            settings["base_url"] = config.OPENAI_BASE_URL
        _made[made_from] = OpenAIEmbeddings(**settings)
    return _made[made_from]


def describe() -> dict:
    """What the web page shows about the model in use. Never includes the key."""
    if config.MODEL_PROVIDER == "mock":
        return {"provider": "mock", "model": "practice model (no key, no cost)"}
    return {"provider": config.MODEL_PROVIDER, "model": config.MODEL}


def usage(message) -> dict:
    """How many tokens a reply cost: those sent to the model and those it wrote."""
    counts = getattr(message, "usage_metadata", None) or {}
    return {
        "prompt_tokens": counts.get("input_tokens", 0) or 0,
        "completion_tokens": counts.get("output_tokens", 0) or 0,
    }


def text(message) -> str:
    """The words of a reply. A model can decline to answer: it then sends a "refusal"
    in place of its words, and that is what the person should be shown."""
    return message.text or (getattr(message, "additional_kwargs", None) or {}).get("refusal") or ""


def explain(error: Exception, model: str = "", setting: str = "MODEL") -> str:
    """Turn an error from a model call into words that are safe to show on the page.

    Use it wherever a model is called:

        try:
            reply = model.invoke(messages)
        except Exception as error:
            raise ModelError(explain(error)) from error

    The provider's own wording can include part of the key or account details, so it
    goes to this terminal only (with anything key-shaped removed), never to the page
    or the log.

    model and setting say which model was being called and which line of .env names
    it: the chat model unless told otherwise.
    """
    if isinstance(error, (ModelError, practice_model.Rejected)):
        return str(error)  # already in plain words

    import openai

    model = model or config.MODEL

    detail = re.sub(r"sk-[A-Za-z0-9_*.\-]+", "sk-(hidden)", str(error))
    if config.OPENAI_API_KEY:
        detail = detail.replace(config.OPENAI_API_KEY, "(hidden)")
    print(f"[model] {type(error).__name__}: {detail}")

    if type(error).__name__.endswith("RefusalError"):
        return "The model declined to answer."  # it was reached, and said no (structured output raises this)
    if isinstance(error, openai.AuthenticationError):
        reason = "the provider did not accept the key. Check OPENAI_API_KEY in your .env file."
    elif isinstance(error, openai.PermissionDeniedError):
        reason = f"this key is not allowed to use the model '{model}'. Choose another for {setting} in your .env file."
    elif isinstance(error, openai.RateLimitError):
        reason = (
            "the provider says the rate limit or the spending limit has been reached. "
            "Wait a minute and try again. If it keeps happening, look at your credit and your limit on the provider's website."
        )
    elif isinstance(error, openai.NotFoundError):
        reason = f"the provider does not know a model called '{model}'. Check {setting} in your .env file."
        if config.OPENAI_BASE_URL:
            reason += " Check OPENAI_BASE_URL too: a wrong address gives the same error (it usually ends in /v1)."
        if setting == "EMBEDDING_MODEL":
            reason += " If your provider offers no embedding model, set EMBEDDING_MODEL=mock to use the practice vectors."
    elif isinstance(error, openai.APITimeoutError):
        reason = f"no answer arrived within the time limit ({config.MODEL_TIMEOUT:g} s). Try again."
    elif isinstance(error, openai.APIConnectionError):
        reason = "there was no connection to the provider. Check the internet connection, and OPENAI_BASE_URL if you set it."
    elif isinstance(error, openai.BadRequestError):
        reason = "the provider rejected the request. The reason is printed in the back end's terminal."
    else:
        reason = f"something unexpected went wrong ({type(error).__name__}). The details are printed in the back end's terminal."
    return "The model could not be reached: " + reason
