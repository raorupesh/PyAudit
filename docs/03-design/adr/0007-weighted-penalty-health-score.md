# 0007. Weighted-penalty health score with per-category caps

- Status: Accepted
- Date: 2026-08-22

## Context
Stakeholders need one comparable number (BR-02) that can drive a CI gate (BR-05). The six
audits measure very different things, on very different scales. Options considered:
1. A weighted average of normalised sub-scores.
2. Start at 100 and subtract penalties.
3. Pass/fail rules only.

## Decision
Option 2, starting at 100 and subtracting penalties, with:
- **Capped** penalties for maintainability signals: complexity ≤ 20, static ≤ 20, dead code ≤ 10, coverage ≤ 15;
- **Uncapped** penalties for exploitable risk: 10 per HIGH and 3 per MEDIUM bandit finding, 5 per vulnerable dependency;
- **No penalty** for audits that could not run;
- a floor of 0 and grades A/B/C/D/F at 90/80/70/60.

The formula is a pure function in `scorer.py`.

## Consequences
- Easy to explain ("you lost 9 points for 9 pylint warnings"), and the worked example in the Detailed Design reproduces the self-audit score exactly.
- Maintainability penalties can remove at most 65 points in total (20 + 20 + 10 + 15), so a codebase with only style and complexity problems bottoms out at 35. Real security issues and vulnerable dependencies have no cap, so they can always drive the score down to fail the gate.
- The weights are judgement calls rather than empirically calibrated. Changing them changes everyone's scores, so weight changes are treated as a **minor** version bump and noted in the CHANGELOG.
- `scorer.py` has no dedicated unit tests yet; its 74 % line coverage comes indirectly from CLI tests (Test Plan gap G-1).
