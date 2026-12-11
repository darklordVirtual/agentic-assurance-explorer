# Use in GitHub issues and discussions

Install from the implementation branch until reviewed and merged:

```sh
git clone -b design/aae-foundation https://github.com/darklordVirtual/agentic-assurance-explorer.git
cd agentic-assurance-explorer
python -m pip install .
aae examples/synthetic-trace.jsonl --adapter adc --source synthetic-fixture --revision demo --classification public --synthetic --out build/demo
```

Open build/demo/replay.html offline. Paste build/demo/report.md into an issue or discussion for native Mermaid. For an Actions job summary, append the Markdown to GITHUB_STEP_SUMMARY. A report is a partial projection and not verification. Use explicit source revision and independently authorize public release.

For a GitHub issue, optionally create an Issue Artifact using the official API from your authenticated local GitHub CLI. This is an explicit publication step, never run by AAE. Only use a reviewed public report:

```sh
gh api --method POST -H 'X-GitHub-Api-Version: 2026-03-10' repos/OWNER/REPO/issues/NUMBER/artifacts -f type=embedded_html -f name='AAE evidence explorer' -F body=@build/demo/replay.html
```

Open the returned html_url and select Preview. If unsupported, paste the Markdown instead. Discussion posts support Mermaid; HTML issue artifact attachment is an issue feature. No automated posting or private source ingestion. The HTML does not fetch external assets. Publication and browser preview are not yet qualified by CI.

## Inputs
- nosai.agv: individual crosswalk or vocabulary YAML, selected mappings/terms.
- aacp: federation edge, assessment, or run record JSON.
- adc: one action_trace.jsonl or telemetry JSONL; no raw arguments projected.
- remora: selected public declarations YAML or JSON.
- mgav.aggregate: explicitly approved aae.aggregate/1 JSON with metric label/value/unit/scope; never raw cases.
- abs: provisional alias for ADC trace shape only; not qualified against ABS.
- Custom Python adapter: implement function (Projection, decoded document), explicitly register with ADAPTERS; no dynamic plugin execution.

The first version is intentionally partial: no schema-complete native coverage, report comparison, true state reconstruction, SVG export, or qualified multi-stream clock synchronization yet. Never infer missing events or independent verification.
