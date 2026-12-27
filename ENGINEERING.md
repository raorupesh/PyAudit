# PyAudit: engineering guide

## Business requirements

Maintainers need a prioritized view of quality issues without combining separate reports manually.

**Required outcome**: Distinguish checks that did not run from checks that found no issues.

**Acceptance scenario**: Scan a small trusted fixture before and after removing an unused import. Compare the file and line references in JSON and HTML and check the status of unavailable modules.

## Architecture

```mermaid
flowchart LR
    A["Project files"] ==> B["Audit runners"] ==> C["Scoring"] ==> D["Terminal and HTML and JSON reports"]
```

**Implementation and design references**: [pyaudit/runner.py](pyaudit/runner.py) · [pyaudit/scorer.py](pyaudit/scorer.py) · [docs/README.md](docs/README.md) · [docs/02-requirements/BRD.md](docs/02-requirements/BRD.md)

**Design tradeoff**: Coverage can execute project code. Use isolated trusted fixtures for test runs and keep coverage off for unfamiliar repositories.

## Software development lifecycle

This is a proposed change and release process. The checks below are acceptance criteria, not a historical test report.

1. **Plan**: Record the affected user journey and a reproducible example of the current behavior. Use the acceptance scenario above as the starting point.
2. **Design**: Identify the boundary that changes in the diagram. Describe the input, expected result and failure behavior before changing the implementation.
3. **Build**: Keep the change and its fixture together. Update the linked reference if the observable behavior changes.
4. **Verify**: Run pytest and compare two fixture reports. Retain the tool versions with the expected findings.
5. **Release and maintain**: Record the revision, environment and observed results. Recheck the acceptance scenario after publication. If it regresses, restore the last verified revision and attach the failing example to the follow-up issue.

## Future enhancements

These proposals are outside the current release commitment.

* **Next**: Group recurring findings by owner using an optional local mapping file.
* **Later**: Offer a report view focused on findings introduced since a selected baseline.

## Reuse

The [MIT license](LICENSE) covers original contributions by Rupeshwar Rao. Other contributors retain their rights. Third-party code, course materials, datasets, media and dependencies remain subject to their respective terms.
