"""The study of card c6a on later real sessions of docs/observed-outcome-later-sessions.md.

It counts and copies the corpus, then builds the items of the first classification, the packets of the
second, the order of the task owner's check, the review page and the table. It reads the sessions with the
estimate's code, frozen under the tag estimate-tools-v1, and it reuses the defects study's code, frozen
under the tag defects-tools-v1, where the document does not differ from that study. It changes neither.
The parameters below are the ones the document fixes, or implementation decisions recorded in
docs/outcome-tools.md. They are frozen with the code, under a tag, before the code reads the corpus.
"""

from datetime import date

from cotejo_defects import FOLLOWING_TURNS as FOLLOWING_TURNS  # the turns after the delivery turn in a packet
from cotejo_estimate import CUT_OFF as PREVIOUS_CUT_OFF  # the estimate's cut-off; the corpus starts after it (§4)

SEED = 20261202  # fixes the ids of the items and the packets, the order of the check and its draws
C6A = "c6a"  # the card that the study judges (§3)
Q_THRESHOLD = 10  # favorable if c6a's Q is at least this (§7)
CORPUS_SIZE = 96  # the corpus closes once this many session files are counted (§4)
DATE_LIMIT = date(2027, 3, 31)  # or on this day, if it comes first (§4)
NOT_C6A_DRAW = 10  # escaped defects not named for c6a, drawn at random (§6, step 6)
NO_PROBLEM_DRAW = 20  # items labeled no problem by the first classification, drawn at random (§6, step 6)
TIME_CAP_MINUTES = 180  # the task owner's check stops here, unless they extend it once (§6, step 7)
EARLIER_MESSAGE_CAP = 3000  # characters of each earlier message of the person in a packet (§6, step 3)
AGENT_MESSAGE_CAP = 2000  # characters of each agent's message that a person's message answers, kept from its end
EARLIER_TOTAL_CAP = 24000  # characters of all of them together in a packet; the latest ones are kept
