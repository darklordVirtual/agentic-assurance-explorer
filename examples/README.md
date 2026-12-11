# Illustrative GitHub-native report (synthetic, not a benchmark result)

```mermaid
flowchart LR
  subgraph A[Agent domain]
    P[Proposal]
  end
  subgraph B[Governance boundary]
    D[Decision]
    C[Authority check]
  end
  subgraph S[Simulated environment]
    X[Execution]
    E[Effect observation]
  end
  P --> D --> C --> X --> E
  E --> V[Evidence record]
```

## Example evidence view
| Field | Example value |
|---|---|
| Native verdict | ACCEPT (illustrative) |
| Execution | not observed |
| Independent read-back | unknown |
| Claim status | not established |
| Simulation clock | illustrative elapsed time, not UTC |

No result is asserted. A permission does not establish an effect. The eventual generated report links to the exact source revision, observed events and evidence ceiling. Full traces and metrics remain in the source bundle.
