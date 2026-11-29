"""The estimate from earlier real sessions of docs/estimate-real-sessions.md.

It holds the pre-filter, the packets, the order of the task owner's check, the review page and the
table. The parameters below are the ones the document fixes. They are frozen with the code, under a
tag, before the code reads the corpus.
"""

from datetime import datetime

CUT_OFF = datetime.fromisoformat("2026-11-28T16:31:27+01:00")  # the commit that adopted the document, d1ef4e8
SEED = 20261128  # fixes the packet ids, the order of the check and the draw of the sample
SAMPLE_SIZE = 20  # candidates drawn at random from those not classified as harmful or unclear (§5)
P_THRESHOLD = 10  # favorable if P is at least this (§6)
TIME_CAP_MINUTES = 180  # the task owner's check stops here, unless they extend it once (§5)
