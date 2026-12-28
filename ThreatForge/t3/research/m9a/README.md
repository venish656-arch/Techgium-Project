# ThreatForge M9A • reproducible offline study

Use Windows PowerShell from Techgium-Setup/ThreatForge with the verified Python 3.12 environment, archived M4B–M8 evidence and existing external QA tooling. Preserve the uncommitted M9A sources. Do not use Python -O. Only use the generated fictional inputs. No external data or installation is needed.

```powershell
$ErrorActionPreference='Stop'
$env:PYTHONUTF8=1
$root=(Resolve-Path ..\..\ThreatForge-Research-Results).Path
$py='.\.venv\Scripts\python.exe'
$qa='..\..\ThreatForge-Research-Tools\qa4d\Scripts\python.exe'
$env:M4C_RUN="$root\M4C\run-20261227T082330361601Z"
$env:M4D_RUN="$root\M4D\run-20261227T112738169677Z"
$env:M5_RUN="$root\M5\run-20261227T134028550251Z"
function Invoke-StudyStep { & $py @args; if($LASTEXITCODE){throw "Study step failed"} }
$line=Invoke-StudyStep -m t3.research.m9a.protocol
$d=$line -replace ' [a-f0-9]{64}$',''
Invoke-StudyStep -m t3.research.m9a.selection freeze $d
Invoke-StudyStep -m t3.research.m9a.selection select $d
Invoke-StudyStep -m t3.research.m9a.run $d first
Invoke-StudyStep -m t3.research.m9a.run $d repeat
Invoke-StudyStep -m t4.integration_research.m9a.performance $d
Invoke-StudyStep -m t3.research.m9a.decision $d
Invoke-StudyStep -m t3.research.m9a.audit $d
Invoke-StudyStep -m t3.research.m9a.dashboard $d
& $qa t3/research/m9a/qa.py $d
if($LASTEXITCODE){throw 'Browser verification failed'}
& $qa t3/research/m9a/reports.py $d
if($LASTEXITCODE){throw 'Report rendering failed'}
Invoke-StudyStep -m pytest -q t3/test_m9a_study.py t4/test_m9a_runtime.py -ra
Invoke-StudyStep -m pytest -q t3 t4 -ra
foreach($part in 'shared','t3','t4'){Invoke-StudyStep check.py $part}
Invoke-StudyStep -m pip check
Invoke-StudyStep -m t3.research.m9a.verify $d
Start-Process (Join-Path $d 'ThreatForge_Research_Observatory.html')
```

Each new run creates a unique UTC directory. Freeze builds both splits and checks duplicate names. Select uses development only, with leave-family and leave-domain diagnostics. The locked run checks version pins and evaluates scoring, missing and conflicting evidence, paired inference, review sensitivity, distractors, matching cost, coverage and semantic parity. The first and repeat labels must be distinct. Compare their deterministic artifacts with decision. The audit independently counts outcomes and ranks. Performance uses five subprocesses. Wall clocks, profiles, process environment, Pareto membership, browser output and timestamped reports may change. The audit and recommendation files distinguish those observations from frozen evidence.

Read first/details.json for per-edge components and exclusion losses. For A0 the production-weight terms precede an exact-name gate. A6 adds the two-feature guard. Margin zero includes exact ties. Multiple or insufficient answers never enter primary counts. Wrong auto rate in metrics is conditional on automatic decisions. Cases with no automatic decisions have undefined precision. The missing-slot intervention preserves latent labels and records collisions separately. The candidate count in robustness.csv is the recovered function count. Extra functions are rounded per architecture. Empty sources model a counterfactual absence, not a parser defect. Anonymous generated signals have no external ground truth.

The frozen revision is 9A.1. A different experiment needs separate pins, dataset and analysis text. Keep the original run unchanged. For the original archive verification use python -m t3.research.m9a.verify <run-directory> --check with the same source tree. This evidence archive does not replace the source checkout.
