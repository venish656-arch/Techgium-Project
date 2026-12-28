# T1 handover • ThreatForge v1

Use the ThreatForge directory containing check.py from the reviewed M8 branch t3-t4 or integration after merge. Use Python 3.12 with the existing pinned requirements.txt, t3/requirements.txt and t4/requirements.txt in the same environment. On a fresh environment run:

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r t3/requirements.txt -r t4/requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe check.py t3
.\.venv\Scripts\python.exe check.py t4
.\.venv\Scripts\python.exe -m pytest -q t4/test_adapter.py
~~~

T1 passes reviewed shared models in memory. Both adapters are synchronous.

* t3.adapter.analyze(architecture: Architecture, sources: list[Source]) -> Plan
* t4.adapter.validate(plan: Plan) -> Results

~~~python
from shared.models import Architecture, Results, check_plan, check_results
from shared.samples import sample, sources
from t3.adapter import analyze
from t4.adapter import validate

architecture, files = sample(Architecture), sources()
plan = check_plan(architecture, files, analyze(architecture, files))
results = check_results(plan, validate(plan))
payload = results.model_dump_json()
assert check_results(plan, Results.model_validate_json(payload)) == results
by_case = {row.case_id: row for row in results.results}
~~~

Replace sample inputs with the approved architecture and inert Source records. Never execute submitted text. Preserve the validated Plan across the call. Catch shared validation errors at the service boundary and use existing contract error handling. Reject invalid input without manufacturing a verdict.

Join Result.case_id to Case.id, then Case.threat_id to Threat.id and interface_id to its mapping. A provisional review association needs human review. An unmatched interface has no source link. Even a matched source provides context only. Reviews without cases remain untested. An empty Plan case list returns empty Results with undefined coverage and satisfaction.

PASS means the native fictional observation agreed with the requirement. FAIL means a usable observation differed. ERROR means observation evidence was unavailable or invalid. Display evidence and duration_ms as recorded. Zero milliseconds is valid. M6 flags model fictional conditions independently of M5 communication. No physical enforcement is demonstrated.

T1 owns API routes, persistence, revision handling and frontend integration. T2 extraction, T1 service integration, cross-team error handling and the complete user workflow still require team verification in M9. The standalone Integration Observatory replays research evidence outside T1.
