"""Free parameters of the two models, declared once so a test can count them.

The repository must not be able to claim a parameter count that the code does
not hold, which is what happened to the projected "three against two" of the
preparation report. Every entry here names where the number comes from, and
`predictions/parameter-budget.md` is checked against this module by
`tests/test_budget.py`, so the document and the code cannot drift apart.

A parameter is `free` when its value was chosen by this project to meet a target.
It is `fixed-lit` when it is read from a published source, and `shared` when the
two models are made to use the same one, in which case it is counted once, on
both sides, since neither model gains an advantage from it.

The cortex is not counted on either side: its parameters are those of Klatzmann
et al., Table S1, or are recorded as departures in docs/decisions.md. Neither is
the switch, whose parameters come from Phillips and Robinson via Skeldon et al.
and are frozen by commit before any data is opened. The ascending limb adds
nothing: it reads the cortical current directly, in the unit equation 22 takes,
and reuses the hierarchy threshold the marking already needs.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["FREE", "TEST_5_ONLY", "VARIANT_A_PRIME", "Parameter", "count_free"]


@dataclass(frozen=True)
class Parameter:
    """One parameter, and what the models owe to it."""

    name: str
    models: tuple[str, ...]
    note: str


#: Every parameter this project chose. Order is the order of the document.
FREE: tuple[Parameter, ...] = (
    Parameter(
        "vigilance amplitude",
        ("B",),
        "absent from the article and from the code template; the saved runs put "
        "it between 0 and 700 pA, mostly 65 to 105",
    ),
    Parameter(
        "vigilance GABA factor",
        ("B",),
        "multiplicative factor on the GABA_A conductances, `vigilance_gaba`; one "
        "leaves the shared cortex unchanged, and no value is fitted yet",
    ),
    Parameter(
        "marking amplitude",
        ("A",),
        "the counterpart of the vigilance amplitude; 60 pA, from decision 15",
    ),
    Parameter(
        "hierarchy threshold",
        ("A", "B"),
        "shared by decision 13, so that the two models reach the same areas; the "
        "authors' code sets index >= 10, which is a choice, not a published value",
    ),
    Parameter(
        "reciprocal inhibition",
        ("A",),
        "26.5, the smallest value meeting both targets of Mysore and Knudsen; it "
        "is the mechanism of model A and cannot be removed without removing A",
    ),
    Parameter(
        "divisive inhibition",
        ("A",),
        "1.0; decision 16b records that it constrains the circuit in its own "
        "right and is not absorbed by the reciprocal term",
    ),
    Parameter(
        "sensory readout",
        ("A",),
        "maximum rather than mean over the sensory areas; a discrete choice, "
        "counted because it decides whether model A has a window at all, and "
        "made after seeing a measurement, which docs/decisions.md states",
    ),
)


#: What variant A-prime adds to model A. Kept out of FREE on purpose: the variant
#: was declared after simulations showed that model A as specified does not
#: silence the cortex, and the comparison of record is A against B.
VARIANT_A_PRIME: tuple[Parameter, ...] = (
    Parameter(
        "switch GABA factor",
        ("A",),
        "factor on the GABA_A conductances of the cortex while the switch sits "
        "on its sleep branch, `cortex_under_switch`; no value is fitted",
    ),
)


#: What test 5 adds, to both models and to that test alone. No other test feeds
#: a graded physical stimulus into the models, so it stays out of FREE.
TEST_5_ONLY: tuple[Parameter, ...] = (
    Parameter(
        "nociceptive input gain",
        ("A", "B"),
        "current per degree of stimulus temperature; it enters the selector "
        "directly in model A and somatosensory cortex in model B, and no value "
        "is fitted",
    ),
)


def count_free(model: str) -> int:
    """How many free parameters a model carries, shared ones included."""
    if model not in ("A", "B"):
        raise ValueError("model must be A or B")
    return sum(1 for parameter in FREE if model in parameter.models)
