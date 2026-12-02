# Profile activity graph — operational standard

## Data and trust boundary
The graph reads GitHub's public contribution calendar for the last 31 completed UTC dates. Counts are public-calendar contributions, not a count of commits or an engineering performance metric. The calendar HTML is not a supported stable API. No PAT, private repository permission, external rendering endpoint, or third-party Python dependency is required.

## Execution
Daily at 01:23 UTC (08:23 Cambodia time), manually through Actions, or when generator/test/workflow files change on master. No pull-request execution. The checkout action is SHA-pinned. The publishing job uses the repository-scoped ephemeral token and stages only assets/activity.svg. No forced push.

## Acceptance criteria
- All offline unit tests pass.
- The calendar supplies all 31 consecutive days with valid counts; missing data is never treated as zero.
- SVG is valid XML, deterministic for identical input, and generated locally.
- A failed fetch, validation, or push does not replace the last published good graph.
- Workflow succeeds and the committed SVG is visible in the profile; browser caching may delay visibility.

## Local verification
`python3 -m unittest discover -s scripts -p 'test_*.py'`

`python3 scripts/generate_activity.py` (network access to github.com required).

## Recovery
Inspect the Actions run if refresh fails. Retry transient failures through the workflow UI. If GitHub changes its calendar markup, update the parser and fixture tests together; do not bypass validation or introduce estimated counts. Native contribution history remains linked from the README. Review pinned action updates and runner changes periodically. Public repository scheduled workflows can be disabled after inactivity; inspect workflow status if updates stop. Keep existing graph data during outages.

## Scope
This standard covers the activity graph. The profile's external icon, typing and badge services are separate dependencies.
