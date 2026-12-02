# Profile activity graph — operational standard

## Data and trust boundary
The graph reads GitHub's public contribution calendar for the 31 calendar dates ending yesterday in Asia/Phnom_Penh (ICT, UTC+7). GitHub's original daily buckets are preserved; aggregate counts cannot be re-bucketed into local event days. Counts are public-calendar contributions, not a count of commits or an engineering performance metric. The calendar HTML is not a supported stable API. No PAT, private repository permission, external rendering endpoint, or third-party Python dependency is required.

## Execution
Daily at 01:23 UTC (08:23 Cambodia time), manually through Actions, or when generator/test/workflow files change on master. No pull-request execution. The checkout action is SHA-pinned. The read-only generation job transfers one validated SVG via a same-run artifact; the independent publishing job revalidates it and uses the repository-scoped ephemeral token and stages only assets/activity.svg. No forced push. The publisher fetches and rebases onto current master with up to three push attempts, and refuses obsolete implementation or conflicting graph changes. Checkout v7.0.1 uses Node.js 24.

## Timezone standard
The date window uses the IANA timezone Asia/Phnom_Penh, not the runner's local clock. The SVG identifies ICT (UTC+7) as the selection window, not the timezone of individual GitHub contributions. The daily refresh remains 08:23 ICT. The renderer is deterministic; no wall-clock refresh timestamp is embedded.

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
This standard covers the activity graph. The profile uses repository-hosted domain and introduction SVGs and plain contact links. All README visual assets are repository-hosted. The toolkit uses locally stored static paths from a pinned Simple Icons revision plus original generic Java and AWS symbols. See ASSET_SOURCES.md. The activity graph reports contributions, active dates and peak daily count from the same validated 31-day window; it does not imply productivity or separately count pull requests. New SVGs use color-scheme and reduced-motion CSS where supported.

## Profile motion standard
Active profile assets use self-contained SVG/CSS, finite entrance and accent animations (under five seconds), and a static default state. Reduced-motion media queries disable motion. The activity chart animation changes only presentation, never the contribution counts, dates, scales, or geometry. All active SVGs continue to pass the existing allowlist; no additional runtime dependencies or permissions are introduced. GitHub image rendering and client animation support may vary.
