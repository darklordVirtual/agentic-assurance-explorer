# Agentic Assurance Explorer (AAE)

**Inspect architecture, authority, interoperability, simulation and evidence without leaving GitHub.**

AAE is a proposed vendor-neutral, read-only visualization and evidence projection layer. It does not execute tools, make governance decisions, verify a claim merely by drawing it, or issue certification.

Design priorities: GitHub-native Markdown/Mermaid and Actions summaries first; optional self-contained HTML in GitHub Issue Artifacts (public preview), offline replay and GitHub Pages second. No mandatory server or database. Existing project terminology and evidence ceilings remain authoritative.

Initial scope: NOSAI Agent Governance Vocabulary (AGV), AACP federation edges and conformance, Agentic Datacenter (ADC), REMORA, approved MGAV aggregate exports, and future simulation domains such as ABS. The public project never imports private holdout material.

Status: initial design; no renderer, adapters, qualified integration, or benchmark results yet. License and governance decisions are pending maintainer approval. Contributions must respect upstream source and artifact licenses.

## Architecture (proposed)

```mermaid
flowchart LR
    A[AGV crosswalks] --> N[Read-only adapters]
    B[AACP records] --> N
    C[ADC run bundles] --> N
    D[REMORA public evidence] --> N
    E[Approved aggregate exports] --> N
    N --> V[Validated versioned projection]
    V --> M[GitHub Markdown and Mermaid]
    V --> S[Actions summary]
    V --> H[Offline HTML replay]
```

Each projection retains provenance, scope, native identifiers, unknowns and non-claims. Simulator time, execution time and playback time are independent. No live control connection.
