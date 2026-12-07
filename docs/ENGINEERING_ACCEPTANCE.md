# Evidence-based engineering acceptance: from code to reliable delivery

An engineering note by [ROEURNZ](https://github.com/roeurnz), using this repository's public contribution graph and SVG profile assets as a reproducible case study. A feature being runnable is not the same as a feature being accepted for use.

## Define the acceptance boundary

Before changing a system, agree on the expected behavior, source of truth, failure behavior, security boundary and evidence required. Treat the definition of done as a series of distinct checks, not a subjective percentage or elapsed working time.

| Gate | Expected evidence in this profile repository |
| --- | --- |
| Functional correctness | The graph represents exactly 31 consecutive GitHub calendar dates, using the Cambodia date-selection window. |
| Data integrity | Missing or malformed calendar values cause generation to fail; they are not silently replaced with zero. |
| Reproducibility | Identical reviewed badge manifests and graph inputs generate identical output. |
| Security | The generator has read-only repository access, and the publishing job validates a same-run artifact before staging only the graph. |
| Accessibility | Important text and metrics remain readable without motion; a text-only profile is available. |
| Operational acceptance | The workflow completes and the expected asset is committed. Browser rendering and caching are checked separately. |

These gates describe the implementation in [the operational standard](./ACTIVITY_GRAPH.md), not a general certification of all software or infrastructure.

## Separate implementation, verification and release

A useful status model distinguishes three questions.

1. **Implemented:** Does the code address the agreed requirement?
2. **Verified:** Were the required checks actually executed against the exact revision?
3. **Accepted for use:** Does the real user-facing behavior meet the requirements, with remaining limitations disclosed?

A successful offline unit test does not prove that an external service is available, that a CI runner starts, or that a browser renders the result correctly. Record blocked and unexecuted checks instead of counting them as passes.

## Run reproducible checks

From the root of this repository, with Python 3 and the reviewed source:

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/generate_toolkit.py --check
python3 scripts/generate_profile_controls.py --check
```

The first command exercises the committed unit tests. The generator checks detect asset drift without contacting an external rendering service. See [the implementation guide](./ENGINEERING_PROFILE.md) for the graph generator and data-fetch boundary.

## Test the negative path

For a contribution graph, successful rendering alone is insufficient. Review the conditions under which an update must be rejected:

- A calendar day is absent or its count cannot be parsed.
- The returned document comes from an unexpected host, exceeds the input limit, or has an unexpected content type.
- An SVG includes disallowed markup or references.
- The publishing artifact differs from the expected file or the generator has changed since the workflow started.

The important outcome is that the previous valid graph remains available rather than publishing a visually plausible but unverified replacement. The [generator](../scripts/generate_activity.py), [validator](../scripts/validate_svg.py), [workflow](../.github/workflows/profile-activity.yml) and their tests are the concrete reference points. A test fixture is not a report of a live outage.

## Record the evidence for a decision

For each release candidate, preserve the exact commit or tree, commands executed, results, run links, remaining risks and the person responsible for acceptance. A review can then distinguish actual evidence from a claim made in a status update.

A practical release checklist:

- [ ] Requirements and scope reviewed.
- [ ] Source revision identified.
- [ ] Functional and negative-path checks executed.
- [ ] Security boundaries checked.
- [ ] Actual user-facing behavior verified.
- [ ] Remaining limitations and recovery path recorded.

Marking a box is not itself evidence. Link the corresponding result.

## Apply this approach beyond the example

In mobile development, a screen that renders is not necessarily a complete feature: API contracts, permission denial, offline and error states, device behavior, accessibility and business rules must be verified. In backend engineering, a successful endpoint response does not prove tenant isolation, authorization, transactional correctness or recovery. Use the same acceptance discipline, but define the relevant checks for each system.

The goal is to deliver useful, reliable software rather than maximize activity statistics.

## Related reading

- [Secure, self-hosted animated profile architecture](./ENGINEERING_PROFILE.md)
- [Operational standard](./ACTIVITY_GRAPH.md)
- [Security policy](../SECURITY.md)
- [ROEURNZ GitHub profile](https://github.com/roeurnz)
