# ThreatForge · Defensive Policy Lab

Extract and open ThreatForge_Defensive_Policy_Lab.html directly. It includes all state records. No server, transport configuration or external service is used in the lab.

## Reproduce from ThreatForge in Windows PowerShell

~~~powershell
.\.venv\Scripts\python.exe -m t4.policies.evaluate
$run = .\.venv\Scripts\python.exe -m t4.policy_demo.build
Start-Process (Join-Path $run ThreatForge_Defensive_Policy_Lab.html)
& ..\..\ThreatForge-Research-Tools\qa4d\Scripts\python.exe t4\policy_demo\qa.py $run
~~~

Both Python entry points independently run the study and create fresh external UTC folders under ThreatForge-Research-Results\M6. The optional last command uses Playwright and installed Edge for offline QA, screenshots and the one-page PDF. Compare the ten deterministic SHA256 entries in manifests/policy_manifest.json across runs. The separately recorded M5 communication includes variable run IDs and timings.

## Method

models.py validates native Booleans. engine.py dispatches one field to each pure function in rules.py. In state IDs the six digits mean authorized, size_within_policy, fresh, debug_locked, image_approved and value_in_range, respectively. A one means true. The ordinary state is S111111.

Authorization, length, freshness and range describe simulated gateway conditions. Image approval and debug lock are local model labels. True yields ACCEPT and false yields REJECT except for debug lock, which reports LOCKED or UNLOCKED. These labels describe inputs only. There is no hardware, image inspection or cryptographic verification.

scenarios.py creates stable state and observation identities. observations.py independently declares the truth table and enumerates the six-dimensional Boolean space. Each input is toggled from every starting state. Both directions are recorded. Isolation compares entire observations, including explanations. Five fresh enumerations and one seeded shuffle are indexed by state ID. Repetitions are consistency checks on the same examples. Each full study uses one separate M5 ordinary reading, followed by an independent permission-off profile. No Boolean observation controls the communication path.

The dashboard selects Python records by key and exports the current evidence. Use the six switches, the scenario menu and Details. Comparison selectors are independent. In Coverage, search and filter the states, then choose one to open it. Present starts the tour. Use left/right arrows or the buttons. Escape exits. Reset restores the ordinary state.

Coverage is limited to six independent flags. No combined decision, real-world assurance or shared verdict is produced. M7 will address expected-versus-observed comparisons. M8 will address the public adapter. The existing T4 adapter remains mock.

## Judge tour

Allow about nine seconds per scene. Pause for questions.

1. Show the six controls and distinguish observations from future verdicts.
2. Read the ordinary acceptance count and the separate lock state.
3. Clear permission. Point out the single changed observation.
4. Open Authorization and follow the highlighted branch to its explanation.
5. Compare a local lock flag with a gateway decision. No physical access occurs.
6. Compare ordinary and permission-off profiles side by side.
7. Use the isolation matrix to explain single-input changes.
8. Show the state table and coverage counts.
9. Read the reference agreement, repeated evaluations and shuffle result.
10. Show the separate delivery and policy evidence. Explain the pending verdict stage.

Fallback: use screenshots 01 through 06 and the PDF. For a detailed example, filter policy_observations.csv by S011111.
