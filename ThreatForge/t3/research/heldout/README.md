# Held-out study v1

First freeze protocol.json (seed 7304 for authoring order), then author semantic pairs, distractors and one null per architecture. Shuffle rows and declaration order separately from annotations. Freeze both files before inference. SHA256 uses LF line endings. dataset.load checks all three digests, M4B separation, inert structure, parser identity, uniqueness and label coverage. The seed describes the ordering process, not a generator for the hand-written semantics. The files are authoritative.

Codex authored both domains and intended matches without predictions. This is a synthetic holdout after M4C exploration, without independent human validation. Each reference uses design key, interface ID and filename:function. Anonymous review CSV omits predictions and intended labels. Have reviewers label it before consulting reference_review_sheet.csv. Preserve v1 and record any adjudication in a new version.

B1–B3 and H0 reuse A1–A4. H1/H2 use M1/M2 and H3 uses W1. The primary comparison is H1 minus H0 decision accuracy. Pair metrics include provisional links. Wrong targets add FP and FN. Missed counts abstentions on linked rows. Missing means incomplete on the architecture side. No hypothesis selected for deployment.

Run the sibling explainability build from ThreatForge. It repeats the full seven-method evaluation and compares serialized records before exporting.
