"""Checks the practice model's stand-in for an embedding model.

It counts words. These tests pin down what that gives you, and what it cannot.
"""
import math

import pytest

from app import config, llm, practice_model


def embed(texts: list) -> list:
    return llm.embeddings().embed_documents(texts)


def closeness(a: list, b: list) -> float:
    """Cosine similarity of two vectors that already have length 1."""
    return sum(x * y for x, y in zip(a, b))


def test_each_text_gets_one_vector_of_length_one_in_the_same_order():
    vectors = embed(["writing a CV", "preparing for an interview"])
    assert len(vectors) == 2 and all(len(vector) == practice_model.EMBEDDING_SIZE for vector in vectors)
    assert all(math.isclose(math.sqrt(sum(v * v for v in vector)), 1.0) for vector in vectors)
    assert vectors == embed(["writing a CV", "preparing for an interview"])  # the same every time
    assert llm.embeddings().embed_query("writing a CV") == vectors[0]  # one text: the same vector


def test_a_word_is_counted_in_the_same_place_on_every_machine_and_in_every_run():
    # A store on disk holds vectors made in an earlier run: they are only comparable if the places never move.
    assert practice_model.EMBEDDING_SIZE == 16384
    assert (practice_model._slot("python"), practice_model._slot("cv")) == (14704, 9313)


def test_texts_that_share_words_are_closer_than_texts_that_do_not():
    question, cv, interview = embed(
        ["how long should my CV be", "keep your CV to two pages", "practise your answers before the interview"]
    )
    assert closeness(question, cv) > closeness(question, interview)


def test_the_practice_vectors_know_nothing_about_meaning():
    cv, resume, banana = embed(["CV", "resume", "banana"])
    assert closeness(cv, resume) == closeness(cv, banana) == 0.0  # a real embedding model would differ


def test_capital_letters_and_very_common_words_make_no_difference():
    assert embed(["The CV"]) == embed(["cv"])


def test_nothing_in_gives_nothing_out_and_a_text_with_no_words_to_count_is_close_to_nothing():
    assert embed([]) == []
    empty, common, cv = embed(["", "the of and", "cv"])
    assert empty == common == [0.0] * (practice_model.EMBEDDING_SIZE - 1) + [1.0]  # never all zeros: a store cannot compare those
    assert closeness(empty, cv) == 0.0


def test_the_practice_vectors_are_used_whenever_no_real_model_is(monkeypatch):
    assert llm.uses_practice_embeddings()
    assert isinstance(llm.embeddings(), practice_model.PracticeEmbeddings)
    assert llm.embeddings() is llm.embeddings()  # made once
    monkeypatch.setattr(config, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key-not-real")
    assert not llm.uses_practice_embeddings()
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "mock")
    assert llm.uses_practice_embeddings()


def test_an_unknown_provider_is_refused_in_plain_words(monkeypatch):
    monkeypatch.setattr(config, "MODEL_PROVIDER", "something-else")
    with pytest.raises(llm.ModelError) as caught:
        llm.embeddings()
    assert "Use auto, openai or mock" in str(caught.value)
    with pytest.raises(llm.ModelError):
        llm.chat_model()
