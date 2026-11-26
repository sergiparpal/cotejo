"""The measurement bench of SPEC.md §9.3.

It runs Claude Code on the bench tasks in the two arms of §9.3, the baseline
with Cotejo in observation mode and Cotejo with feedback, keeps each run's
final patch, transcript and ledger, judges each patch with tests the agent
never sees, and builds the results table with the rules that
docs/measurement-thresholds.md fixes.
"""

__version__ = "0.1.0"
