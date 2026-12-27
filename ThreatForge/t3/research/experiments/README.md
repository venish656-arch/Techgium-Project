# M4C • Interface mapping experiments

This offline study asks how feature removal, alternative weights, missing evidence
and decision thresholds affect matching. It also measures runtime, examines decision
errors and tests the stability of the greedy versus Hungarian gap. Read the parent
M4B methodology for the frozen inputs and metric definitions. The benchmark is
Codex-authored, synthetic and template-correlated, without independent human labels.

## PowerShell from ThreatForge

~~~powershell
$py = '.\.venv\Scripts\python.exe'
$tools = '..\..\ThreatForge-Research-Tools\.venv'
# Only for first installation, if that external directory does not exist
if (!(Test-Path $tools)) {
  py -3.12 -m venv $tools
  & "$tools\Scripts\python.exe" -m pip install matplotlib==3.11.2 pymupdf==2.3
}
& $py -m t3.research.experiments.run --full --seed 7300
& $py -m t3.research.experiments.run --quick --seed 7300
$root = '..\..\ThreatForge-Research-Results\M4C'
# Select the full run printed by the first command
$run = Read-Host 'Full run directory'
& "$tools\Scripts\python.exe" t3/research/experiments/charts.py $run
$env:M4C_RUN = (Resolve-Path $run).Path
& $py -m pytest -q t3
~~~

Python 3.12.10 runs the numerical code using the original project pins.
The optional renderer uses Matplotlib 3.11.2, NumPy 2.5.5 and Pillow 13.0.0.
PyMuPDF 2.3 supports PDF inspection. No plotting dependency enters production.
Each invocation creates a unique directory under the root or --output-dir outside
Git. Quick keeps every numerical comparison but times only two small sizes.
Compare the 22 non-timing CSVs in data/ by SHA256. Exclude runtime_raw,
runtime_summary, pipeline_stage_timings and scalability_summary. charts/ has
ten PNG/SVG pairs. reports/ has the overview and illustrated PDF/Markdown report.
manifests/ records the environment, settings, raw-data inventory and summary.
The artifact test requires M4C_RUN and otherwise skips. Rendering again in the
same run refreshes its plots, report and inventory.

## Comparisons

A1 uses raw equality, A2 normalized RapidFuzz greedy, A3 weighted greedy and
A4 weighted Munkres. Before comparisons, check frozen hashes and decisions
and verify every E0 mapping against production including status and score.
Features in order are normalized name ratio, known protocol agreement, known
type agreement and normalized field Jaccard. Round the weighted sum to four
decimals. Hungarian costs are 10000 minus scaled score, 10000 for dummy options
and 20000 for ineligible pairs. Sort both axes by ID. Labels enter after assignment.

|Variant|Relative N/P/T/F weights|
|---|---|
|E0 / W0|40/30/20/10|
|E1|0/30/20/10|
|E2|40/0/20/10|
|E3|40/30/0/10|
|E4 / E8|40/30/20/0|
|E5|1/0/0/0|
|E6 / W1|25/25/25/25|
|E7|40/30/0/0|
|W2|60/20/10/10|
|W3|25/50/15/10|
|W4|25/20/45/10|
|W5|25/20/15/40|
|W6|45/35/10/10|
|W7|20/30/30/20|

Normalize each row to sum one. Effect in points = 100 times (production rate
minus variant rate). A negative value favors the variant. Removal changes other
weights, so effects are conditional. Missing evidence scores zero in E/W and M0.
M1 divides the weighted sum by available weight. Usable normalized names and
fields and known nonblank protocols/types must exist on both sides. Disagreement
still counts in the denominator. No evidence gives zero. M2 uses M1 scores but
sends one-feature links to review. All decisions are local research records.

D4 is evaluated separately. For controlled removal use D1, D2 and D6 (60 complete
interfaces including ten nulls). Shuffle 180 optional interface cells (protocol,
type and field collection) with each seed 7300 through 7304. Clear nested prefixes
of 0/25/50/75/100 percent. The metadata_masks table lists removed cells. Pair all
strategies within masks. Means describe repeated copies of the same examples.

Eligibility 0.30–0.75 by 0.05 reruns assignment at automatic threshold 0.75.
Automatic thresholds 0.50–1.00 by 0.05 reclassify the fixed 0.50 assignment.
Review counts as a suggestion only. Undefined ratios are blank/null. Leave out
each architecture or scenario from the paired correct-count gap and divide by
remaining interfaces. Wrong targets, abstentions on links and false links on
nulls partition decision errors. No bootstrap or statistical significance claim.

## Timing and interpretation

Independent workloads pair 10/15, 25/40, 50/75, 100/150 and 200/300 rows/functions.
Each process has a 240 s wall budget. One pilot plus one warmup precede 10 measured
repetitions through 50 rows and 5 thereafter (quick 2). Preserve completed iterations.
perf_counter_ns intervals are converted to ms. Inclusive quartiles, sample SD, mean,
median and extrema exclude warmups. Assignments alternate order on the same
precomputed matrix with new costs per invocation, including cost conversion.
Munkres pads n by m+n to side m+n. Validation times check_plan. Workload generation,
reporting and rendering are excluded. Public analyze is independently timed.
Do not sum overlapping medians. Workloads have strong name alignment and do not
bound worst-case performance. Host scheduling affects results.

Repeated layouts, small sample size, protocol hints embedded in names, ambiguous
zone labels and reuse of M4B limit interpretation. Neither security efficacy nor
real-world accuracy is established. Predeclare any selected alternative and
evaluate once on new independently authored, reviewed, held-out architectures
before proposing production changes. No production settings were changed.
