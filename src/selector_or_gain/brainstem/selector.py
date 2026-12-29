"""The content selector of model A: competition between streams in the brainstem.

Model A needs a brainstem circuit that says *which* stream is selected, where
model B only sets how strong a common drive is. Three published pieces are put
together here, and none of them is this circuit:

- Humphries, Gurney and Prescott (2007) give the anatomy of the brainstem
  reticular formation, but their model selects *actions*, not stimuli, and its
  lateral inhibition carries no mechanism for options of similar strength.
- Mysore and Knudsen (2012) give the computation that is missing: inhibitory
  units that inhibit one another, so that the suppression an option receives
  depends on the *relative* strength of the competing option. Their circuit is
  avian (optic tectum and nucleus isthmi), and the correspondence with the
  mammalian mesopontine tegmentum is an assumption of this project, not a
  published result.
- Klatzmann et al. (2025) give the transfer function, equation 22, already used
  by the shared cortex. Rule 1 of this project asks for one formalism in both
  models, so the selector reuses it rather than the reduced two-variable form of
  Wong and Wang (2006).

What the circuit computes, for options indexed by k, with input strengths v:

    I_k = f(v_k) / (1 + r * I_j)              inhibitory units, j != k
    s_k = f(v_k) / (1 + lambda * sum_j I_j)   output units, j != k

`I` is the steady state of the first line, iterated to a fixed point as in
equations 6 to 8 of Mysore and Knudsen. The suppression of option k is driven by
the *other* options, which is what makes it a competition; the reciprocal term r
is what makes that suppression depend on the relative strength, and so moves the
boundary with the strength of the reference stimulus. With r = 0 the boundary
stops moving: that is the failure their paper reports for a feedforward circuit,
a displacement ratio of 0.03, and `displacement_ratio` here reproduces it.

Units. `v` is a current in pA, as everywhere else in this repository, and f
returns a rate in Hz. `r` and `lambda` are dimensionless, which is a departure
from the plan written in the preparation report: it recommended taking lambda
from J_N,12 = 0.0264 nA of Wong and Wang to keep it out of the parameter budget,
but that coefficient multiplies a dimensionless synaptic variable in a
*subtractive* term, and cannot be carried over to a *divisive* one.

lambda is not a harmless scale convention either, and calling it one would be
wrong: it decides whether the published targets can be met at all. Measured, at
the reference of 500 pA over 400 to 800 pA: at lambda = 1 the smallest r meeting
both targets is 26.5; at lambda = 4 it is 35.1; at lambda = 0.25 **no r up to
400 meets them**, the fall staying at a third of the range. It is therefore a
second quantity that constrains the circuit, fixed here at 1. It is not a
value read from Mysore and Knudsen and cannot be compared with theirs: lambda
divides the output, as their d_out does, but their coefficients multiply
rates of another response function (decision 34). It counts against the
parameter budget of model A (`budget.py`).

The output is deliberately not a hard winner-take-all. Mysore and Knudsen are
explicit that switch-like responses in the optic tectum do not drive the loser to
zero: its response keeps scaling with its own absolute strength. `select` returns
graded weights, and `tests/test_selector.py` holds that to be true.
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import exprel

from selector_or_gain.cortex.parameters import Parameters

#: Largest number of fixed-point sweeps before the iteration is called diverged.
MAX_ITERATIONS = 10_000

#: Convergence is reached when no inhibitory unit moves by more than this, in Hz.
TOLERANCE = 1e-10


@dataclass(frozen=True)
class SelectorParameters:
    """Parameters of the selector.

    `reciprocal` is the one free parameter of the circuit. `divisive` is the
    scale convention discussed in the module docstring. The transfer function
    coefficients are those of equation 22, shared with the cortex, and are not
    free here either: they are read from the cortical parameters so that the two
    cannot drift apart.
    """

    #: Smallest reciprocal strength that meets both published targets at once,
    #: rounded up from the 26.4438 a bisection returns: with the competitor swept
    #: from 400 to 800 pA against a reference of 500 pA, the response falls from
    #: 90% to 10% over a fifth of that range, which is what Mysore and Knudsen
    #: call switch-like, and the switch value follows the reference with a
    #: displacement ratio of at least 0.9. Both the range and the reference are
    #: conventions of this project, not values from their experiment, which is in
    #: degrees per second of looming speed: the number is therefore not
    #: transferable as it stands, and it is the one free parameter of model A's
    #: selector. Measured domain of the fixed-point iteration: every pair between
    #: 380 and 900 pA settles up to r = 100, and the first failures appear at
    #: r = 300, for pairs where one option sits near threshold.
    reciprocal: float = 26.5
    divisive: float = 1.0
    a: float = Parameters().a
    b: float = Parameters().b
    d: float = Parameters().d

    def __post_init__(self) -> None:
        if self.reciprocal < 0.0:
            raise ValueError("reciprocal inhibition cannot be negative")
        if self.divisive < 0.0:
            raise ValueError("divisive inhibition cannot be negative")


class CompetitiveSelector:
    """Competition between streams, by reciprocal inhibition of inhibition."""

    def __init__(self, parameters: SelectorParameters | None = None) -> None:
        self.p = parameters if parameters is not None else SelectorParameters()

    def drive(self, values: np.ndarray) -> np.ndarray:
        """Equation 22 of Klatzmann et al., the transfer function of the cortex.

        Written with exprel, as in the cortex, so that it stays finite where
        a * v equals b.
        """
        p = self.p
        with np.errstate(over="ignore"):
            return 1.0 / (p.d * exprel(-p.d * (p.a * np.asarray(values, float) - p.b)))

    def inhibition(self, values: np.ndarray) -> np.ndarray:
        """Steady state of the inhibitory units, equations 6 to 8 of Mysore.

        The options axis is the last one; any leading axes are carried through,
        so several trials or several reference strengths are solved at once.
        """
        values = np.asarray(values, dtype=float)
        if values.shape[-1] < 1:
            raise ValueError("there must be at least one option")
        feedforward = self.drive(values)
        if self.p.reciprocal == 0.0:
            # No reciprocal term: the fixed point is the feedforward drive, and
            # the suppression of an option no longer depends on its own strength.
            return feedforward
        state = feedforward.copy()
        for _ in range(MAX_ITERATIONS):
            others = state.sum(axis=-1, keepdims=True) - state
            updated = feedforward / (1.0 + self.p.reciprocal * others)
            if np.max(np.abs(updated - state)) < TOLERANCE:
                return updated
            state = updated
        raise RuntimeError(
            "the inhibitory units did not settle; reciprocal inhibition may be "
            "too strong for this fixed-point scheme"
        )

    def rates(self, values: np.ndarray) -> np.ndarray:
        """Output rate of each option, in Hz, before normalisation."""
        values = np.asarray(values, dtype=float)
        inhibitory = self.inhibition(values)
        others = inhibitory.sum(axis=-1, keepdims=True) - inhibitory
        return self.drive(values) / (1.0 + self.p.divisive * others)

    def select(self, values: np.ndarray) -> np.ndarray:
        """Selection weights, summing to one over the options.

        These are the `s_k` the marking of `selection.py` is scaled by. They are
        graded, not one-hot: see the module docstring.
        """
        rates = self.rates(values)
        total = rates.sum(axis=-1, keepdims=True)
        if np.any(total <= 0.0):
            raise ValueError("no option is active; selection weights are undefined")
        return rates / total

    def winner(self, values: np.ndarray) -> np.ndarray:
        """Index of the strongest output. Ties go to the lowest index."""
        return np.argmax(self.rates(values), axis=-1)

    def response_profile(
        self,
        reference: float,
        *,
        bounds: tuple[float, float],
        points: int = 20_001,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Response of the reference option against competitor strength.

        This is the competitor response profile (CRP) of Mysore and Knudsen: the
        reference option is held at one strength while the competitor is swept,
        and what is read out is the reference option's own output rate.
        """
        if bounds[1] <= bounds[0]:
            raise ValueError("bounds must be increasing")
        grid = np.linspace(bounds[0], bounds[1], points)
        pairs = np.stack([np.full_like(grid, reference), grid], axis=-1)
        return grid, self.rates(pairs)[..., 0]

    def _crossing(self, grid: np.ndarray, profile: np.ndarray, level: float) -> float:
        """Where a falling profile crosses a level, by linear interpolation."""
        top, bottom = profile[0], profile[-1]
        if top <= bottom:
            return float("nan")
        target = bottom + level * (top - bottom)
        below = np.flatnonzero(profile <= target)
        if below.size == 0:
            return float("nan")
        i = below[0]
        if i == 0:
            return float(grid[0])
        x0, x1 = grid[i - 1], grid[i]
        y0, y1 = profile[i - 1], profile[i]
        if y0 == y1:
            return float(x1)
        return float(x0 + (y0 - target) * (x1 - x0) / (y0 - y1))

    def switch_value(
        self,
        reference: float,
        *,
        bounds: tuple[float, float],
        points: int = 20_001,
    ) -> float:
        """Competitor strength at the middle of the reference option's fall.

        `nan` when the profile does not fall over the range.
        """
        grid, profile = self.response_profile(reference, bounds=bounds, points=points)
        return self._crossing(grid, profile, 0.5)

    def transition_width(
        self,
        reference: float,
        *,
        bounds: tuple[float, float],
        points: int = 20_001,
    ) -> float:
        """Competitor range over which the response falls from 90% to 10%.

        Mysore and Knudsen call a profile switch-like when this is at most a
        fifth of the range tested.
        """
        grid, profile = self.response_profile(reference, bounds=bounds, points=points)
        return self._crossing(grid, profile, 0.1) - self._crossing(grid, profile, 0.9)

    def displacement_ratio(
        self,
        references: tuple[float, float],
        *,
        bounds: tuple[float, float],
        points: int = 20_001,
    ) -> float:
        """How far the switch value moves when the reference strength moves.

        One is a boundary that follows the reference exactly. Mysore and Knudsen
        report 0.03 for a circuit whose inhibitory units do not inhibit one
        another, because the suppression then depends on the competitor's
        strength alone.
        """
        low, high = references
        if high == low:
            raise ValueError("the two reference strengths must differ")
        first = self.switch_value(low, bounds=bounds, points=points)
        second = self.switch_value(high, bounds=bounds, points=points)
        return (second - first) / (high - low)
