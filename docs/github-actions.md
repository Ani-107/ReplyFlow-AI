# Public verification

The [quality gate](../.github/workflows/quality.yml) runs on pull requests and manual dispatch. The separate [application checks](../.github/workflows/ci.yml) are manual. Both have read-only repository permissions and use synthetic fixtures. Neither releases the application. Browser checks run locally as described in the README. Require the contracts check in repository rules to enforce a merge block.

The earlier release design documents describe possible future infrastructure. Deployment workflows, automatic releases and environment credentials are excluded from this repository.
