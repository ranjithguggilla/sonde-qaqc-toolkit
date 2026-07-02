"""QARTOD-style quality-control flag vocabulary.

Flag values follow the U.S. IOOS QARTOD convention, which is the same
scheme the NERR System-Wide Monitoring Program (SWMP) uses for its
water-quality sonde data. Keeping the integers identical means the
output of this toolkit can be read by anyone already familiar with
CDMO / QARTOD flagged files.

    1  PASS       Test ran and the datum passed.
    2  NOT_EVAL   Test not evaluated (test disabled or not applicable).
    3  SUSPECT    Datum is questionable and should be reviewed.
    4  FAIL       Datum failed and should not be used as-is.
    9  MISSING    Value is missing (NaN / no observation).
"""

PASS = 1
NOT_EVAL = 2
SUSPECT = 3
FAIL = 4
MISSING = 9

LABELS = {
    PASS: "pass",
    NOT_EVAL: "not_evaluated",
    SUSPECT: "suspect",
    FAIL: "fail",
    MISSING: "missing",
}

# Order of severity used when rolling several test results into a single
# aggregate flag. FAIL is worst, then SUSPECT, then PASS. MISSING and
# NOT_EVAL are handled separately by the aggregation logic.
SEVERITY = {PASS: 0, NOT_EVAL: 0, SUSPECT: 1, FAIL: 2, MISSING: 3}


def aggregate(test_flags):
    """Roll a list of per-test flags into one primary flag for a datum.

    Rules (QARTOD-style):
      * If any test reports MISSING, the datum is MISSING.
      * Otherwise the primary flag is the most severe of the remaining
        flags (FAIL beats SUSPECT beats PASS).
      * NOT_EVAL flags are ignored unless they are the only flags present.
    """
    if not test_flags:
        return NOT_EVAL
    if MISSING in test_flags:
        return MISSING
    considered = [f for f in test_flags if f != NOT_EVAL]
    if not considered:
        return NOT_EVAL
    return max(considered, key=lambda f: SEVERITY[f])
