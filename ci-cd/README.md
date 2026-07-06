# ci-cd

**Book Part:** Part VIII, Ch.70 -- Test Execution Orchestration.

Three reference pipelines implementing the same sharded, freshness-gated
execution pattern from Ch.70, one per major CI provider. All three:

1. Check sandbox freshness before running anything (blocks the run if stale).
2. Shard the generated Playwright suite across 4 parallel workers.
3. Upload evidence (screenshots/traces) even if the job fails or is cancelled.
4. Hand off to the qa-assistant's later stages (failure analysis, defect
   filing, reporting) once execution completes.

| Provider | File |
|---|---|
| GitHub Actions | `github-actions/qa-pipeline.yml` |
| Azure DevOps | `azure-devops/azure-pipelines.yml` |
| Jenkins | `jenkins/Jenkinsfile` |

## Adapting these to your environment

Every pipeline here has placeholders to replace:

- **Sandbox freshness check** -- currently a stub that always reports
  fresh; wire this to real sandbox-age tracking (e.g., a small script
  querying your org's last-refresh timestamp) before relying on it.
- **Secrets** (`CLASSIFIER_API_KEY`, `SF_SANDBOX_URL`) -- configured via
  each platform's native secrets mechanism (GitHub Secrets, Azure Pipeline
  variables, Jenkins Credentials) -- never hardcode these.
- **Shard count** -- tune based on your Salesforce sandbox's concurrent-API
  limits, not just CI runner capacity (Ch.70 Design Trade-offs: more
  parallelism can hit API limits before it hits CI capacity limits).

## Why three pipelines instead of one abstracted version

Handbook Ch.66 explicitly favors stage-isolation and replaceability over a
single unified implementation -- a team standardized on Jenkins shouldn't
need to translate GitHub Actions YAML to adopt this pattern. Pick the one
matching your team's existing CI platform; don't run more than one against
the same sandbox concurrently.
