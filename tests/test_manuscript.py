"""Every number of the manuscript is listed with a passage of a versioned source."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r"(?<![\w.])-?\d+(?:\.\d+)?%?"
# numbers of tests and figures, dates, years of references, names
NOT_A_RESULT = (
    r"\d{4}-\d{2}-\d{2}|\((?:19|20)\d\d\)|\b(?:19|20)\d\d\b|ds\d+|9/46d"
    r"|[Tt]ests? \d(?: to \d| and \d|, \d)*|Figure \d"
)


def entries():
    text = (ROOT / "paper/numbers.md").read_text(encoding="utf-8")
    found = re.findall(
        r"- values: (.+)\n  section: .+\n  source: (.+)\n  passage: (.+)\n", text
    )
    assert found
    return [(values.split(", "), source, passage) for values, source, passage in found]


def flat(text: str) -> str:
    return " ".join(text.split())


def test_every_passage_is_in_its_source():
    for _, source, passage in entries():
        assert flat(passage) in flat((ROOT / source).read_text(encoding="utf-8")), (
            source,
            passage,
        )


def test_every_listed_value_is_in_its_passage_or_spelled_out_there():
    words = {"2": "two", "3": "three", "15": "fifteen", "40": "forty"}
    for values, source, passage in entries():
        for value in values:
            bare = value.lstrip("-") if value.startswith("-") else value
            assert bare in passage or words.get(value, "\0") in passage.lower(), (
                source,
                value,
            )


def test_no_number_of_the_manuscript_is_missing_from_the_list():
    text = (ROOT / "paper/manuscript.md").read_text(encoding="utf-8")
    body = re.sub(
        NOT_A_RESULT, " ", text[: text.index("## Code and data availability")]
    )
    listed = {value for values, _, _ in entries() for value in values}
    missing = sorted(set(re.findall(NUMBER, body)) - listed)
    assert not missing, missing
