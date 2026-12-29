"""The parameter budget is counted from the code, not from a claim in prose."""

import re
from pathlib import Path

import pytest

from selector_or_gain.budget import FREE, TEST_5_ONLY, VARIANT_A_PRIME, count_free

DOCUMENT = Path(__file__).resolve().parents[1] / "predictions/parameter-budget.md"


def test_the_two_models_do_not_have_the_same_count() -> None:
    """Stated as a fact, so that nobody can quietly assume they are equal."""
    assert count_free("A") == 5
    assert count_free("B") == 3
    assert count_free("A") > count_free("B")


def test_every_parameter_names_at_least_one_model() -> None:
    for parameter in FREE:
        assert parameter.models
        assert set(parameter.models) <= {"A", "B"}
        assert parameter.note.strip()


def test_the_document_states_the_counts_the_code_holds() -> None:
    """The document and the module must agree, in words and in its table."""
    text = DOCUMENT.read_text(encoding="utf-8")
    numbers = {"5": "five", "3": "three"}
    assert f"carries {numbers[str(count_free('A'))]} free parameters" in text
    assert f"model B {numbers[str(count_free('B'))]}" in text

    rows = re.findall(r"^\| ([A-Z][^|]+?) \| ?(x?) ?\| ?(x?) ?\|", text, re.M)
    counted = {
        "A": sum(1 for _, a, _ in rows if a == "x"),
        "B": sum(1 for _, _, b in rows if b == "x"),
    }
    assert counted == {"A": count_free("A"), "B": count_free("B")}
    assert len(rows) == len(FREE)


def test_limits() -> None:
    with pytest.raises(ValueError, match="model must be A or B"):
        count_free("C")


def test_the_variant_is_counted_apart_and_stated() -> None:
    """Variant A-prime adds one parameter and never enters the count of record."""
    assert len(VARIANT_A_PRIME) == 1
    assert not set(VARIANT_A_PRIME) & set(FREE)
    text = DOCUMENT.read_text(encoding="utf-8")
    assert "Variant A-prime carries six" in text
    assert count_free("A") + len(VARIANT_A_PRIME) == 6


def test_the_parameter_of_test_5_is_counted_apart_and_for_both_models() -> None:
    """Neither model gains from it, and the count of record does not move."""
    assert len(TEST_5_ONLY) == 1
    assert TEST_5_ONLY[0].models == ("A", "B")
    assert not set(TEST_5_ONLY) & set(FREE)
    text = DOCUMENT.read_text(encoding="utf-8")
    assert "Test 5 adds one parameter to each model" in text
