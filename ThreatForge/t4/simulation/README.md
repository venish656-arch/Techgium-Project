# ThreatForge • Virtual ECU Monitor

M5 models ordinary fictional comfort readings. No hardware, user transport settings, firmware execution or defensive validation. Run from ThreatForge using the existing Python 3.12 and python-can 4.6.1 environment.

~~~powershell
.\.venv\Scripts\python.exe -m t4.simulation.scenario
.\.venv\Scripts\python.exe -m t4.demo.build --quick
$run = .\.venv\Scripts\python.exe -m t4.demo.build --full
Start-Process (Join-Path $run ThreatForge_Virtual_ECU_Monitor.html)
~~~

Default build is full. Quick measures a five-reading run plus five independent repeats. Full measures 1, 5, 20 and 50 readings then 100 independent five-reading runs. The sequence repeats the default five fictional comfort points. Each build writes a new UTC directory outside Git. Copy the HTML alone for offline playback. Optional screenshots and PDF use t4/demo/qa.py with the existing isolated Playwright and Edge setup, passing the output directory as its argument.

## Communication and counters

Each run directly constructs three VirtualBus endpoints on a fresh UUID channel. Broadcast copies reach other endpoints, never the sender. Fictional category 1 carries sequence and value from Sensor. Gateway relays the received pair unchanged as category 2. Display skips the original broadcast and accepts only category 2 before updating its history. The sensor's unused incoming copies disappear with its endpoint. The two identifiers and integer layout are local teaching conventions.

Sent and forwarded count completed sends. Gateway and display receipts count intended observations only. Updates count actual history writes. Completion requires the observed pair to match the requested sequence and value. Repeated numbers retain distinct sequence IDs. Completion rate is completed/requested, undefined for zero. Each receive considers at most two copies with 50 ms per attempt. Send timeout applies per receiver. Missing observations and other errors stop the run, preserve prior evidence and count separately. ExitStack closes registered endpoints in reverse order even after partial setup.

Event IDs break timestamp ties. Relative elapsed_ns uses perf_counter_ns from recording start through shutdown. reading_ns spans sensor call through observed pair comparison for each completed reading. Independent run statistics include every run, including incomplete ones. SD uses the sample convention and needs two observations. The event files include all runs keyed by run_id. Simulation summaries cover the selected workload runs. Reliability rows cover the independent repeats. No sleeping or animation enters the measurements.

VirtualBus does not model wiring, arbitration, contention timing, physical faults or vehicle safety. Future M6 can add policy evaluation separately. M8 will connect validation to the public adapter. The current mock is independent.

## Judge tour

Choose five readings, then Present. Use arrow keys to advance and Escape to exit. Outside the tour use Space to play or pause and arrows to step. Restart rewinds the selected run. Reset returns to five readings. Exports give the complete selected recording.

- 0–10 s. Show three separate endpoints on one in-process broadcast channel.
- 10–20 s. Step to the sensor transmission. A send is recorded only after it returns.
- 20–30 s. Point to the gateway observation and sequence.
- 30–40 s. Show the gateway forwarding the same numeric reading.
- 40–50 s. Show the display update from the gateway category.
- 50–60 s. Select a timeline row. Explain the difference between event and reading IDs.
- 60–70 s. Compare the original and displayed points. Repeated values have separate sequence IDs.
- 70–80 s. Read the independent run counts and measured median. Playback speed is illustrative.
- 80–90 s. Explain the limits of virtual communication and pending M6–M8 validation.

Backup: open the screenshots in numerical order and use the CSV and report to show original observations.
