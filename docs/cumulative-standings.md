# Competitive standings and grading

The performance index for round t is the arithmetic mean of the firm's full-precision balanced scorecard results from round 1 through t. Each round has equal weight. Opening values and the four inherited quarters give context only. Higher current market share breaks ties, followed by team key in ascending string order. Display rounding never determines rank.

Each new competitive close stores the current quarter in `firm_score` and `round_rank`, and the overall result in `cumulative_score` and `rank`. APIs use fractions from 0 to 1. The student dashboard displays a percentage. The changes in quarterly performance, four perspectives, competitive advantage and operating evidence remain current-period measures. Existing competitive closes can be read from their original scores without rewriting saved records.

The instructor grade defaults to the average for competitive firms. Existing explicit grading modes remain in effect. A final-round selection or an instructor override changes the grade while the standings stay cumulative. The export retains the latest result in `final_realised_value` and includes `cumulative_index`, `overall_rank` and `grading_mode` for firm-score courses.

## Verification

From backend, run `python -m scripts.verify_standings > standings.csv`. This uses the six named firms, W13 standard support, four inherited quarters and ten course rounds. It compares the prepared implementation, no-investment and neglected rollout scenarios against independently calculated means and ranks. The verification CSV expresses indexes on a 100-point scale.

The prepared scenario gives Northstar first overall at 54.06 and Helio second at 52.45. Helio leads the last quarter at 58.60. These are deterministic regression examples with fixed policy assignments. They do not establish competitive balance across starting positions.

Run `tests/test_workspace_journey.py` with WORKSPACE_DIST pointing to a built frontend for the ten-round browser, instructor and CSV checks. Apply the new Alembic migration during release to align the database default for newly inserted grade configurations.
