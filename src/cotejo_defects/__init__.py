"""The study of the defects of earlier real sessions of docs/defects-real-sessions.md.

It builds the items of the first classification, the packets of the second, the order of the task owner's
check, the review page and the table. It reads the sessions with the estimate's code, frozen under the tag
estimate-tools-v1, and does not change that code. The parameters below are the ones the document fixes, or
implementation decisions recorded in docs/defects-tools.md. They are frozen with the code, under a tag,
before the code reads the corpus.
"""

from cotejo_estimate import CUT_OFF as CUT_OFF  # the same corpus and cut-off as the estimate (§3)

SEED = 20261129  # fixes the ids of the items and the packets, the order of the check and its draws
Q_THRESHOLD = 10  # favorable if some card has a Q of at least this (§6)
OUTSIDE_DRAW = 10  # escaped defects classified outside the catalog, drawn at random (§5, step 6)
NO_PROBLEM_DRAW = 20  # items labeled no problem by the first classification, drawn at random (§5, step 6)
TIME_CAP_MINUTES = 180  # the task owner's check stops here, unless they extend it once (§5, step 7)
FOLLOWING_TURNS = 4  # the turns after the delivery turn that a packet shows (§5, step 3)
