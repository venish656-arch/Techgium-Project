# ThreatForge | Contract v1.0

One Python process on the presenter’s laptop. T1 alone serves HTTP at http://127.0.0.1:8000 and owns storage. Every other member exports exactly one synchronous Python function in their adapter.py. Use the shared Pydantic objects directly. JSON is UTF-8 with snake_case keys, no additional properties. Every declared field is required. Nullable fields use JSON null, missing lists use []. Models include literal version "1.0" at the Architecture, Plan, Results and Project boundaries. No wrappers around them.

## Browser to T1

| HTTP | Body | Success |
|---|---|---|
| POST /api/v1/projects | multipart field design once, firmware repeated 1–10 times | 201 Project REVIEW, revision 1 |
| GET /api/v1/projects/{project_id} | none | 200 Project, current revision |
| POST /api/v1/projects/{project_id}/analyze | JSON {"revision":1,"architecture":<full reviewed Architecture>} | 200 Project ANALYZED, revision +1 |
| POST /api/v1/projects/{project_id}/validate | JSON {"revision":2} | 200 Project VALIDATED, revision +1 |
| GET /api/v1/projects/{project_id}/report | none | 200 PDF after validation |

Numbers above illustrate the first run. Always send the latest revision. Re-analysis replaces the plan and clears validation. A stale request must never overwrite a newer review. Errors for supported routes use {"code":"STALE","message":"Reload the project."} or the same shape with a different code. Use HTTP 404 for unknown projects, 409 for order or stale revisions, 422 for invalid inputs. No silent fallback to mocks. T1 handles unexpected exceptions locally and should add a sanitized 500 response in the final app.

Project keys are version, project_id, revision, stage, modes, architecture, plan and validation. modes maps t2, t3 and t4 to mock or implemented. Before analysis plan is null. Before validation validation is null. Store input bytes or local references privately. Never return a local path. Accept one PNG, JPG, JPEG, PDF, ARXML or XML as design. C/C++ sources use unique simple basenames ending in .c, .cpp or .h, UTF-8, max 500000 characters each. Starter per-file cap is 5000000 bytes. The user reviews the architecture before analysis. No device connections or executing uploaded code.

## Python calls

1. t2.adapter.extract(filename: str, content: bytes) -> Architecture. IDs are opaque strings scoped to one project. Emit deterministic C1, C2 etc. in visual order by row then column. Number interfaces I1, I2 etc. by source order then target and name. Preserve IDs through edits. source_id and target_id refer to components. Use protocol CAN, UART, JTAG, INTERNAL or UNKNOWN. For unknown metadata send null data_type, empty fields, null confidence. A confidence is in [0,1]. Put unclear text or geometry in warnings. Never silently invent edges.
2. t3.adapter.analyze(architecture: Architecture, sources: list[Source]) -> Plan. Source contains filename and text. Use distinct function IDs F1 onward sorted by filename and one-based definition line. Preserve exact source name and line. Each interface needs one mapping. A function can be used at most once. Total score is 0.40 name + 0.30 protocol + 0.20 data type + 0.10 field overlap. Normalize each input to [0,1]. Missing metadata scores zero. Use normalized identifiers for name similarity, exact non-UNKNOWN protocol, exact known type and Jaccard overlap on nonempty field sets. Round to four decimal places before assignment. Allow dummy assignments at zero benefit. Disallow real candidates below 0.50. Maximize total eligible score. Scores from 0.50 up to 0.75 require review, 0.75 and above are matched. Unmatched has null function_id and null score. Treat review links as provisional.
3. T3 creates one ID per threat and per case. Threats refer to interface_id even when unmapped. Cases use threat_id. The UI derives a grouped review tree from interface, threat and case links. This tree visualizes review relationships, not verified attack paths. Risk is likelihood times impact (integers 1–5 each). Severity bands 1–4 low, 5–9 medium, 10–16 high, 17–25 critical. The toolkit is for a fictional classroom model. Present STRIDE entries as policy review items. Keep unsupported CWE values null. No inferred vulnerabilities.
4. t4.adapter.validate(plan: Plan) -> Results. Accept any subset, order or repeated kind with distinct IDs. Return exactly one result for each case_id, including on errors. AUTHORIZATION, LENGTH, FRESHNESS, INTEGRITY and INPUT_RANGE expect REJECT. DEBUG_LOCK expects LOCKED. Opposite outcomes ACCEPT or UNLOCKED are failures. An exception gives actual ERROR and status ERROR. Otherwise PASS only for equality. duration_ms is an integer ≥0. Use evidence from the simulated control. Never copy expected into actual outside the mock. No test means untested.

## What actually runs

After each boundary use Architecture.model_validate, check_plan and check_results. Join by IDs, never list order. Keep data in memory between calls, no waiting on file drops. Demo data is illustrative, not a benchmark. Example analysis request uses the entire contents of fixtures/architecture.json as the architecture value. Open shared/openapi.json for nested types and the fixtures for concrete examples.
