# Building a secure, self-hosted animated GitHub profile

A practical engineering note by [ROEURNZ](https://github.com/roeurnz), software developer. This repository is the working example: it combines an animated GitHub profile README, independent SVG technology badges, and an automated contribution activity chart without a third-party rendering endpoint.

## Design goals

- Keep the professional introduction readable as text, even when images are unavailable.
- Use local SVG assets and CSS motion rather than remote badge or graph services.
- Separate untrusted public data retrieval from repository write permissions.
- Preserve the last valid contribution graph when retrieval or validation fails.
- Keep generated assets reproducible and provide a motion-free alternative.

## Architecture

```text
Reviewed local design manifests
        |
        v
Offline Python generators --> SVG security validation --> README assets

GitHub public contribution calendar
        |
        v
Read-only GitHub Actions generation job
        |
        v
Validated SVG artifact (same workflow run)
        |
        v
Publishing job: revalidate --> stage only activity.svg
        |
        v
Non-force push to the profile repository
```

The [workflow](../.github/workflows/profile-activity.yml) uses separate generation and publishing jobs. The first retrieves public calendar data and runs tests without repository write access. The second receives the generated image, validates it again, and uses a repository-scoped ephemeral GitHub Actions token to publish it. The checkout and artifact actions are pinned to commit SHAs.

No personal access token or third-party Python package is required by the graph generator. The runner and pinned GitHub Actions remain supply-chain dependencies, not a guarantee of absolute security.

## Independent SVG components

The [technology manifest](../assets/toolkit/badges.json) defines 23 independent badges. The [profile controls manifest](../assets/profile-controls.json) defines contact buttons and engineering-domain cards. Each SVG uses a local motion definition, stable text labels, light/dark styling, and reduced-motion media queries. The [asset provenance notes](./ASSET_SOURCES.md) describe the origin of the logo geometry and its limitations.

Run the offline checks from the repository root:

```bash
python3 scripts/generate_toolkit.py --check
python3 scripts/generate_profile_controls.py --check
python3 -m unittest discover -s scripts -p 'test_*.py'
```

To regenerate the badge and control files from their reviewed manifests:

```bash
python3 scripts/generate_toolkit.py
python3 scripts/generate_profile_controls.py
```

The `--check` commands detect differences between the source manifests and committed output. Review the changes before committing.

## Contribution activity and data integrity

The [activity generator](../scripts/generate_activity.py) selects 31 consecutive GitHub calendar dates ending yesterday in Cambodia time (ICT, UTC+7). It retains the original GitHub daily contribution buckets rather than trying to infer individual contribution timestamps from aggregate counts.

The chart's total, active days, peak day, presence strip and plotted line derive from the same validated dataset. Its moving highlight follows the existing line and does not change the underlying values. A missing day causes a failure rather than being silently counted as zero.

To regenerate the live graph, run:

```bash
python3 scripts/generate_activity.py
python3 scripts/validate_svg.py assets/activity.svg
```

This requires network access to GitHub and intentionally reads the public contribution calendar. Its HTML format is not a stable documented API. GitHub Actions schedules and image caches can also delay visible updates. Contribution counts measure calendar activity, not code quality or productivity.

## Security and accessibility

The [SVG validator](../scripts/validate_svg.py) implements a conservative allowlist for the asset formats used in this repository. It restricts unsupported markup, external references and active content. The [security regression tests](../scripts/test_validate_svg.py) cover representative rejected inputs. The allowlist is an additional defense, not a general-purpose SVG sanitizer or independent security certification.

The animated profile keeps meaningful information visible in a static state and provides a [motion-free profile](./PROFILE_STATIC.md). GitHub and the browser determine actual rendering and animation support.

For maintenance, see the [activity graph operational standard](./ACTIVITY_GRAPH.md) and [security policy](../SECURITY.md).

## Related resources

- [Profile and source repository](https://github.com/roeurnz/roeurnz)
- [Professional portfolio](https://www.roeurnz.com)
- [GitHub Actions security guidance](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- [Evidence-based engineering acceptance](./ENGINEERING_ACCEPTANCE.md)
