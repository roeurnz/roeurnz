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
This standard covers the activity graph. The profile uses repository-hosted domain, introduction, toolkit and contact-button SVGs. Contact destinations remain ordinary links. All README visual assets are repository-hosted. The toolkit uses locally stored static paths from a pinned Simple Icons revision plus original generic Java and AWS symbols. See ASSET_SOURCES.md. The activity graph reports contributions, active dates and peak daily count from the same validated 31-day window; it does not imply productivity or separately count pull requests. New SVGs use color-scheme and reduced-motion CSS where supported.

## Profile motion standard
The active profile uses continuous, low-frequency decorative motion: dual orbital paths, slow trace and scan accents, six independent domain and three contact icon motions, 23 independent technology badge motions, and a continuous 12-second graph-line highlight with a subtle endpoint pulse. The name, role, technology labels, chart geometry and statistics are always readable; no information depends on animation. Reduced-motion media queries disable all active animations. The README also links to a motion-free, text-based profile alternative. The graph is deterministic. A pair of decorative overlay strokes exactly duplicates the measured polyline, and the computed dash length makes the highlight travel at a constant speed along the actual plotted path. The static line and daily data points remain visible throughout, and reduced motion hides the overlay. The animation never changes the source counts, date window, axis scales or chart geometry. All active SVGs remain subject to the existing security allowlist, with no new runtime dependencies or permissions. GitHub controls image rendering and does not provide a custom pause button inside a README; browser and OS motion preferences remain supported where the image renderer honors them.

## Independent technology badges
The toolkit contains 23 local SVG images, each with its own keyframes, staggered phase, and light and dark styling. Logos retain the previously reviewed geometry. The labels and pill boundaries remain fixed while the icon or a small decorative detail moves. The inline README toolkit images have identical 120 by 35 pixel display dimensions, an intrinsic 144 by 42 SVG canvas, and wrap naturally on narrower screens. The previous combined toolkit is retained as a legacy asset, not used by the README.

The reviewed manifest is `assets/toolkit/badges.json`; `scripts/generate_toolkit.py` regenerates all assets deterministically without network access. CI runs `python3 scripts/generate_toolkit.py --check`, validates every SVG, and verifies the active README image references. All loops honor reduced-motion preferences, and the text-only profile remains available. Browser rendering and line wrapping still require visual acceptance.

## Independent profile controls
Three contact buttons and six domain badges each use a dedicated SVG and a distinct continuous CSS motion (globe meridian, connection pulse, email dispatch, mobile scan, web loading, server I/O, architecture routing, cloud deployment and AI inference). The contact destinations are unchanged. Labels and frames remain stationary. Domain cards include a concise scope description and can wrap naturally. Contact buttons use directional affordances only for real destinations. AI research describes an area of interest, not a credential. The manifest `assets/profile-controls.json` and `scripts/generate_profile_controls.py` support reproducible offline regeneration and CI drift checks. The previous combined domain image is retained as a legacy asset. The domain badges are informational rather than links; contact buttons are standard README links. Reduced-motion support hides decorative signals or stops the globe animation. No JavaScript, external resources or new permissions are introduced.

## Profile design system v13
The hero depicts a connected engineering system with ambient packet and orbit animations; the introduction remains readable and has a slow accent. Contact controls and domain cards share a midnight surface, restrained cyan accents, soft corners and theme-aware text. The v13 content-sized badge layout was superseded by v14; its individual motion definitions remain intact. The chart uses a header-first layout and a binary daily-presence strip (filled means at least one contribution) alongside the unchanged linear contribution plot. The strip, metric values and motion overlay all derive from the same 31 source dates. The motion-free profile includes the same domain descriptions and grouped technologies. Visual appearance and browser line wrapping require manual acceptance; CI checks reproducible assets, source data and security.

## Profile layout correction v14
The screenshot of the v13 deployment showed mismatched badge heights and excessive whitespace between technology groups. The v13 sources used different badge widths and a uniform intrinsic height; the screenshot appeared to display older pill-shaped images at those newer widths, consistent with stale image caching. The active toolkit now uses fresh `assets/toolkit/v14/` URLs, a uniform intrinsic canvas (144 x 42), explicit 120 x 35 README dimensions, and one centered wrapping grid with no intermediate category headings. The old badge URLs remain legacy assets for compatibility and are still validated. All 23 motion definitions and icon geometry are preserved. The text-only profile retains categorized technologies. The contact and domain images also have explicit display heights. Tests enforce active asset paths, exact aspect ratio, independent animations and reproducibility. Live GitHub rendering is separate from repository and CI verification.
