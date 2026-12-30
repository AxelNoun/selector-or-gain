"""Anchored prediction of the dose factor after lesion, for etomidate and
propofol, from published concentration-effect quantities.

Consumes: nothing on disk; the quantities cited below, entered by hand, all read
          in the text of the two articles named.
Produces: a table on standard output: the dose factor that model A predicts for
          a 30% lesion, once x0 = C0/EC50 and n are anchored.
Assumption: working hypothesis, not verified: the concentration at the level of
            the MPTA is proportional to the systemic dose. Neither source tests
            it. It is what allows a drive factor to be read as a dose factor.

Sources
[1] McGrath M., Hoyt H., Pence A., Jayakar S.S., Zhou X., Forman S.A.,
    Cohen J.B., Miller K.W., Raines D.E. (2020), "Competitive Antagonism of
    Etomidate Action by Diazepam: In Vitro GABAA Receptor and In Vivo
    Zebrafish Studies", Anesthesiology 133(3):583-594,
    doi:10.1097/ALN.0000000000003403, PMC7944240.
[2] Pence A., Hoyt H., McGrath M., Forman S.A., Raines D.E. (2022),
    "Competitive Interactions Between Propofol and Diazepam: Studies in
    GABAA Receptors and Zebrafish", J Pharmacol Exp Ther 383(3):238-245,
    doi:10.1124/jpet.122.001337, PMC9667980.

Both use the same behavioural assay (photomotor response of the zebrafish larva)
and the same recombinant receptor (alpha1beta3gamma2L), which makes C0 and EC50
commensurable within each agent.

Usage: python scripts/preparation/ancrage_occupation.py
"""

TARGET = 1.438  # Dv+ at 30% lesion / control, computed by lesion_mpta.py

AGENTS = [
    # name, C0 (uM), EC50 (uM), n, origin
    (
        "Propofol, potentiation (Hill)",
        0.75,
        6.0,
        1.6,
        "[2]: C0 = 0.75 uM, EC50 = 6.0 uM, n = 1.6, all read",
    ),
    (
        "Propofol, potentiation (Schild)",
        0.75,
        4.6,
        1.6,
        "[2]: EC50 = 4.6 uM by Schild analysis, read",
    ),
    (
        "Propofol, most favourable 95% CI bounds",
        1.2,
        3.2,
        1.1,
        "[2]: high C0, low EC50, low n, bounds read",
    ),
    (
        "Propofol, least favourable 95% CI bounds",
        0.46,
        11.0,
        2.1,
        "[2]: low C0, high EC50, high n, bounds read",
    ),
    (
        "Etomidate, direct activation",
        0.66,
        76.0,
        2.1,
        "[1]: C0 = 0.66 uM, EC50 = 76 uM, n = 2.1, all read,"
        " but direct activation is NOT the anaesthetic regime",
    ),
]


def dose_factor(x0, n):
    r0 = x0**n / (1 + x0**n)
    r1 = TARGET * r0
    if r1 >= 1.0:
        return None
    return ((r1 / (1 - r1)) ** (1.0 / n)) / x0


print("Predicted dose factor for a 30% lesion of the MPTA\n")
print(f"{'case':>44} {'C0/EC50':>9} {'n':>5} {'factor':>9}")
values = []
for name, c0, ec50, n, _ in AGENTS:
    x0 = c0 / ec50
    f = dose_factor(x0, n)
    values.append((name, f))
    txt = "satur." if f is None else f"{f:.2f}x"
    print(f"{name:>44} {x0:>9.4f} {n:>5.1f} {txt:>9}")

print("\nOrigin of each line:")
for name, _, _, _, src in AGENTS:
    print(f"  - {name}: {src}")

prop = [f for name, f in values if name.startswith("Propofol") and f]
print(f"\nPropofol envelope, full anchoring: {min(prop):.2f}x to {max(prop):.2f}x")
print("Measured after lesion (Minert, Baron & Devor 2020):")
print("  propofol  136% +/- 58%  (that is 0.78x to 1.94x)")
print("  etomidate 147% +/- 50%  (that is 0.97x to 1.97x)")
