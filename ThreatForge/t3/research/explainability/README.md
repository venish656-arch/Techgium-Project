# ThreatForge · Explainable Analysis Lab

Double-click ThreatForge_Interactive_Demo.html after extracting the bundle. It works alone. No server, external assets or installation needed to view it.

## Reproduce in Windows PowerShell

From ThreatForge with the existing Python 3.12 shared/T3 environment and NetworkX. By default the original full run is read from the external M4C results directory, run-20261227T082330361601Z. For another machine point M4C_RUN at a complete rendered M4C run (see experiments README).

~~~powershell
.\.venv\Scripts\python.exe -m t3.research.explainability.build
$run = (Get-ChildItem ..\..\ThreatForge-Research-Results\M4D -Directory -Filter 'run-*' | Sort-Object Name -Descending | Select-Object -First 1).FullName
Start-Process (Join-Path $run ThreatForge_Interactive_Demo.html)
& ..\..\ThreatForge-Research-Tools\.venv\Scripts\python.exe t3\research\explainability\visual.py $run
.\.venv\Scripts\python.exe -m pytest -q t3 -ra
~~~

The optional visual step uses Matplotlib 3.11.2 in the separate M4C environment. The existing M4C artifact test needs M4C_RUN. Optional Edge QA uses Playwright in a separate environment. Run qa.py with the generated directory as its argument.

## Reading the display

1–5 select views. Present starts the guided tour. Use arrows, Fullscreen and Exit. Reset clears annotations and restores the first fixture. Click SVG nodes, drag the canvas, scroll to zoom and use Export SVG. Select a queue row and candidate to annotate. Reject releases a held function for a local alternative. Export JSON before reset or closing. Annotations never write to Plan.

T3 analyzes only inert fictional source strings. NetworkX directs component → interface → target and interface → function, separately interface → review → control and review → case. Keys are scoped by architecture and type. Pending cases could later join real T4 evidence by case ID. No simulation runs here.

Name ratio, exact known protocol/type equality and field Jaccard use production calculations. Sum 40/30/20/10 weighted terms then round to four places. Evidence mass sums available weights including known disagreements. Local margin is first minus second. Nearby alternatives are within strictly 0.05 of best. Small <0.05, moderate <0.15, else larger. Ties sort by ID. Contested means eligible elsewhere. Local loss is best minus selected. Global gap subtracts the optimum excluding the selected link from the optimum, up to 8 interfaces and 12 functions. Zero means equal objectives. Missing diagnostics are N/A.

All lab presets use the Python M4C solver on the selected design only. Every production matrix and assignment is checked against T3. JavaScript displays exact stored results, without a second solver. Eligibility and automatic presets vary one cutoff each. Restore resets to production. Reference reveal is a teaching aid, not access control. Embedded answers are inspectable. Methods and provenance are recorded in heldout_manifest.json. M4C timing is historical and machine dependent. Synthetic references are Codex-authored, prediction-independent and not independently reviewed. No automatic production promotion or security guarantees.
