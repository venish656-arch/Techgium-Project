# ThreatForge Validation Lab • PID 07300

Open ThreatForge_Validation_Lab.html directly in Edge. Present walks through native evidence, one discrepancy, a missing observation, restoration and research. Arrow keys advance or return. Escape exits. PASS means agreement, FAIL means an observed difference, ERROR means unavailable evidence. Review-only items are untested.

## Reproduce from ThreatForge with the existing project and QA environments

~~~powershell
$run = .\.venv\Scripts\python.exe -m t4.validation_research.evaluate
.\.venv\Scripts\python.exe -m t4.validation_demo.build $run
& ..\..\ThreatForge-Research-Tools\qa4d\Scripts\python.exe t4\validation_demo\qa.py $run
Start-Process (Join-Path $run ThreatForge_Validation_Lab.html)
~~~

Supply a fresh run explicitly. The builder verifies hashes before reading data. Repeat the three generation commands with a second run. Compare deterministic entries of manifests/validation_manifest.json. Only per-case nanoseconds and derived milliseconds are removed from normalized evidence. Timing measurements, timestamps, runtime metadata and rendered outputs vary. The manifest records the parent revision, uncommitted paths and source hashes. The parent alone does not contain M7.

Each profile digit selects native, replacement or unavailable in Plan order (0, 1, 2). The independent table maps REJECT to REJECT / ACCEPT / ERROR and LOCKED to LOCKED / UNLOCKED / ERROR with labels PASS / FAIL / ERROR. Correct recognition divides the diagonal by each reference row. Unexpected success divides false passes by reference FAIL plus ERROR. Completeness divides unique returned planned IDs by planned count. Coverage divides PASS plus FAIL by planned count. Satisfaction divides PASS by conclusive count. Traceability counts required linked cases separately from optional mappings. Empty denominators are undefined. Isolation counts transitions where precisely one verdict and its stable evidence change. The finite profiles share inputs. No hardware, real enforcement, source execution or field validation occurs.
