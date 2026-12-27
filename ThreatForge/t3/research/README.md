# ThreatForge M4B synthetic matching study

## Questions and scope

Measure (1) recovery of labelled pairs by the production weighted Hungarian matcher,
(2) differences from raw equality, normalized fuzzy matching and weighted greedy,
(3) effects of spelling, missing metadata and competition, (4) automatic, provisional
and unmatched frequencies, and (5) consistency with the two fictional review policies.
This is a controlled functional evaluation. No supplied C is compiled or executed.

## Frozen data

Version 1.0, generator 1.0, Python 3.12, seed 7300. Codex authored the synthetic
concepts, semantic correspondences and unmatched decisions before comparing methods.
There is no independent human annotation or review. The generator emits the inputs and
labels separately from a shared design recipe. Labels are independent of predictions,
but their authorship and inputs are correlated. The generator imports no matcher.
The candidate order and opaque interface IDs are randomized deterministically.
The labelled identity is architecture + filename + unique function name. No parser
sequence number is a reference. Ground truth rows include justification and provenance.
Only interfaces and parsed candidates enter predict(). Labels are joined after selection.

Every scenario has four fictional displays (comfort, lighting, audio and garden),
five interfaces per display. D1–D5 have 20 links each. D6 has 10 links and 10 nulls.

|Scenario|Manipulation|
|---|---|
|D1|Raw identical identifiers with known metadata and a distractor|
|D2|Case, acronym, separator and spacing changes|
|D3|Synonyms and abbreviations, including handlers without protocol hints|
|D4|Unknown protocol, missing type, missing fields, partial fields and combined omissions|
|D5|Competing zones, repeated labels, shared types and generic alternatives|
|D6|One through four intended handlers per display plus distractors|

The three JSON files in data/ are frozen source artifacts. dataset.py checks SHA256
after normalizing CRLF to LF, validates models and ID coverage and compares every
expected declaration in the one-definition-per-line format with parser output.
Any parsing loss stops the study. Do not discard failures or change labels after
measurement. Document annotation corrections in a new version with new hashes.

## Algorithms specified before comparison

All methods operate separately per architecture with identical candidates, lexical
ID order, one-to-one assignments and zero-benefit dummy options. Only A3 and A4
use metadata beyond names. Scores are rounded to four decimal places before selection.

* A1 uses case-sensitive raw equality only. The first unused exact candidate by ID
  wins, including for duplicate labels. Production exact instead normalizes names
  and requires weighted eligibility, so it is unsuitable for A1.
* A2 uses production normalization (case and acronym boundaries, lowercase,
  separators collapsed to spaces) and RapidFuzz ratio divided by 100. Greedy by row.
* A3 and A4 consume the same production matrix and assign() implementation.
  Score = 0.40 name + 0.30 known protocol equality + 0.20 known type equality
  + 0.10 normalized field-set Jaccard. Missing features score zero without
  redistribution. A3 takes the best remaining candidate per row. A4 minimizes
  global cost via Munkres. Each A4 result is compared with analyze().
* Scores below 0.50 are ineligible. From 0.50 to below 0.75 is review,
  then matched. A1 links have score 1. Scores are not calibrated probabilities.
  Compare A3 with A4 to isolate assignment. A1 versus A4 also changes features.
  The objective is the sum of eligible assigned scores in units of 1/10000.
  Optimal similarity need not give optimal semantic accuracy.

## Counting rules

Suggestions include matched and review. TP is a correct non-null pair. FP counts
incorrect non-null suggestions, including links on null references. FN counts missed
reference links. A wrong target on a linked row counts in both FP and FN, but only
once in decision errors. TN counts correct nulls. N counts interfaces.

* Accuracy = (TP + TN) / N. Errors = N minus correct decisions.
* Precision = TP / (TP + FP). Recall = TP / (TP + FN).
  F1 = 2 TP / (2 TP + FP + FN), zero for missed positives with no suggestions.
* Null recall = TN / reference nulls. Linked = TP + FN. Nulls = N minus linked.
* Only matched is automatic. Automatic coverage, review rate and unmatched rate
  divide their respective status counts by N. Review is an abstention for automatic use.
  Correct and wrong automatic and provisional counts use exact labelled identity.
  Automatic precision divides correct automatic by all automatic. Linked automatic
  coverage divides correct automatic by reference links.
* Overall rows pool counts (micro). Macro means average defined scenario rates
  equally and report the contributing scenario count. Zero denominators yield JSON
  null or blank CSV. All scenario counts remain available. CSV rates are unrounded
  fractions; multiply by 100 and display two decimals for presentation.

## Separate fictional policy checks

Fourteen designs contain sixteen interface contexts. Inputs vary labels, order,
metadata, protocol, route and mapping status. Expected context tags are authored
before running the engine. policy_coverage.py separately transcribes the supplied
educational plan topics and case links; it does not import the engine rule table.
The reference and implementation share the same specification, limiting independence.
Join by scenario-local interface ID, category and review topic, then by threat ID for
case kind and expected outcome. Recognition requires every expected topic on a
supported interface. Restraint requires no emitted item on an unsupported one.
Item coverage divides expected minus missing by expected. Case correctness divides
correct single links by expected links. Review-only preservation counts topics with
no case. Risk consistency checks multiplication and ID checks reject dangling links.
No real-world detection or security assurance is measured.

## Reproduce in Windows PowerShell

Run from ThreatForge with the existing project environment and Git available.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q t3
.\.venv\Scripts\python.exe -m t3.research.evaluate
.\.venv\Scripts\python.exe -m t3.research.evaluate --output-dir ..\..\M4B-repeat
~~~

The default destination is ThreatForge-Research-Results/M4B beside the clone.
Nonempty destinations receive a new UTC-named child. No files are overwritten.
Optional recipe verification uses python -m t3.research.generate with a new directory
outside Git. The evaluator always reads frozen files, never regenerates them.
Compare SHA256 of every output except experiment_manifest.json. Compare its dataset
hashes separately since time, command and environment can vary. Keep the uncommitted
research sources with the results until they have a versioned commit.

|File|Contents|
|---|---|
|dataset_summary.csv|Per-scenario counts and parser exclusions|
|predictions.csv|Every decision, score, status and reference|
|overall_metrics.csv|Micro counts and rates|
|scenario_metrics.csv|Scenario counts and rates|
|assignment_comparison.csv|Integer totals, counts and changed targets with scores|
|mismatches.csv|Incorrect decisions only|
|policy_coverage.csv|Per-context policy counts|
|evaluation_summary.json|Counts, micro and macro rates, comparisons and policy totals|
|experiment_manifest.json|UTC timestamp, command, versions, Git state, hashes and settings|

CSV uses UTF-8 with BOM for Excel. JSON is UTF-8.

## Limits and next questions

The small, template-correlated sample may favor the specific naming scheme and
author assumptions. Hidden zone identities can be impossible to infer. Only D6
includes nulls. D3 sometimes changes protocol evidence too. No thresholds or
weights were tuned. Two fictional policies cannot establish general coverage.
No production readiness, publication readiness or real-world accuracy is claimed.
Future M4C could isolate feature contributions and measure runtime across sizes.
M4D could show ambiguous mappings and review links in a graph. Neither is included.
