# ReconX Stage 34 — Temporal Diffing and Change Tracking

## 1. Overview
API surfaces evolve rapidly over development lifecycles. Attack surface monitoring requires identifying newly introduced routes, deprecated/removed endpoints, modified HTTP methods, newly declared parameters, and API version migrations. `ApiTemporalDiffTracker` provides automated differential analysis between any two API intelligence sessions or between historical archive snapshots and current production scans.

## 2. Differential Analysis Dimensions
Given a baseline session $S_1$ and a current session $S_2$, `compute_diff(S_1, S_2)` computes:

1. **New Endpoints (`new_endpoints`)**:
   Endpoints present in $S_2$ that did not exist in $S_1$ ($P_2 \setminus P_1$). Useful for discovering unreleased features, shadow APIs, and expanded surface area.
2. **Removed / Deprecated Endpoints (`removed_endpoints`)**:
   Endpoints present in $S_1$ but absent in $S_2$ ($P_1 \setminus P_2$). Useful for identifying deprecated routes that may still exist on unpatched staging servers.
3. **Modified Methods (`modified_methods`)**:
   Endpoints common to both sessions where the set of declared, observed, or inferred HTTP methods has changed.
4. **New Parameters (`new_parameters`)**:
   New query or path parameter placeholders introduced on existing endpoints in $S_2$.
5. **Version Transitions (`version_changes`)**:
   Endpoints that transitioned between API versions (e.g. `/v1/users` -> `/v2/users`).

## 3. Data Representation
Output is serialized into the strongly-typed `ApiEndpointDiff` schema and recorded in the SQLite table `api_endpoint_diffs` for historical playback and alerting.
