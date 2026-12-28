"""Render the same measured sections to Markdown and browser print input."""
from shutil import copyfile
from ..integration_research.evaluate import T4, save

QA = """What changed in M8? | T4 now delegates to M7 and validates its shared Results.
How can you tell? | Spies see M7 and M6 calls. Changing a test reading gives FAIL and withholding it gives ERROR.
How does a Plan become Results? | Each case selects one fictional condition. M6 reads it and M7 compares the observation with the requirement.
Why preserve the schema? | T1 can consume existing shared models without a new route or migration.
What if case order changes? | Join by case_id. The reverse and shuffle experiments compare the entire stable record.
What about repeated kinds? | Distinct IDs receive separate results even for the same policy.
What is metamorphic testing? | Change one input and check a predicted relationship between the two outputs.
Why use it? | It can detect broken invariants without complete independent mapping labels.
What happens without a reading? | The affected case receives ERROR. The requirement is unresolved.
How do you check isolation? | Compare every other verdict, observation and evidence string against native records.
What about review-only items? | They have no case and remain untested. Coverage reports them separately.
What does end-to-end mean? | In-memory public T3 analysis through public T4 Results with both shared checks.
How are links established? | Case IDs link results. Threat and interface IDs connect reviews to optional source associations.
How do M5 and M6 differ? | M5 demonstrates isolated communication. M6 evaluates independent fictional flags.
Does a PASS establish vehicle safety? | No. It means the simulated observation matched a requirement.
Which stage takes longer? | {bottleneck}
How should T1 integrate? | Use the handover example and validate models at each boundary.
What remains outside scope? | Extraction, HTTP, persistence, frontend behavior and hardware.
How can we reproduce it? | Use the recorded source hashes, pinned environment and README commands. Compare deterministic files.
What comes next? | M9 should exercise team integration, independent examples and reproducibility checks."""

README = r"""# Integration Observatory • PID 07300

Open ThreatForge_Integration_Observatory.html locally. Present starts the tour. Use left/right arrows and Escape. This is precomputed fictional evidence. No live execution or physical verification occurs.

From ThreatForge with the project and external Edge QA environments:

~~~powershell
$run = .\.venv\Scripts\python.exe -m t4.integration_research.evaluate
.\.venv\Scripts\python.exe -m t4.integration_demo.build $run
& ..\..\ThreatForge-Research-Tools\qa4d\Scripts\python.exe t4\integration_demo\qa.py $run
Start-Process (Join-Path $run ThreatForge_Integration_Observatory.html)
~~~

Repeat in a new run and use python -m t4.integration_research.verify FIRST SECOND to verify and package the second run using the project environment. Source hashes identify local edits that may be absent from the recorded revision.

Scenario S00 uses the original demonstration. S01–S16 are self-authored structural variants. No external mapping ground truth is implied. Counts are pooled across cases, reviews or interfaces as indicated. Completion uses all attempted scenarios. Contract compliance uses produced sets. Completeness counts distinct valid result IDs. Coverage counts conclusive results per planned case. Satisfaction divides PASS by conclusive cases. Traceability and evidence count linked and explained cases per planned case. Review coverage uses distinct reviews with a case. Association availability counts mapped interfaces including provisional links. Empty denominators are undefined.

Relation agreement counts satisfied applicable tests including execution errors in the denominator. NA requires an unmet precondition. Repeat uses MR01, serialization uses MR08 and MR09. Containment counts isolated unavailable or invalid evidence experiments. MR13–15 use test-only replacements. Trial ordering is fixed by seed 7308 where shuffled.

Stable records preserve all case semantics except duration_ms. Timings, timestamps, run identifiers, environment metadata and renderings vary. Raw durations are retained separately. CSV and JSON evidence is under data. See manifests for provenance, browser checks and SHA256 values.
"""


def reports(out,d,m):
    dest = out/"reports"
    s = d["summary"]
    metrics = s["metrics"]
    score = lambda k: "/".join(map(str,metrics[k][:2]))
    stats = d["timing"]["stats"]
    full = [x for x in stats if x["stage"]=="Pipeline"]
    biggest = full[-1]["interfaces"]
    lead = max((x for x in stats if x["interfaces"]==biggest and x["stage"]!="Pipeline"),
               key=lambda x:x["median"])
    slower = f"At {biggest} interfaces, {lead['stage']} had the largest separate median ({lead['median']:.3f} ms). Internal costs overlap."
    native = d["runs"]["S00"]["counts"]
    states = s["states"]
    sections = [
        ["01    Public adapter integration",[
            ["Executive summary",f"{score('completion')} scenarios completed. {score('contract')} produced result sets passed shared validation. {score('relations')} applicable transformations satisfied their declared relationships."],
            ["Motivation and objective","A mock can return the expected value without acquiring evidence. M8 tests whether real Python adapter calls preserve identity, explain outcomes and contain unavailable observations."],
            ["Architecture","T1 supplies shared Architecture and inert Source records. T3 parses and assigns functions, generates STRIDE prompts and validates Plan. T4 delegates to M7, which acquires M6 observations. The public boundary checks Results again."],
            ["Native demonstration",f"{native['functions']} functions • {native['mappings']} associations • {native['reviews']} reviews • {native['planned']} cases • {native['PASS']} PASS • {native['FAIL']} FAIL • {native['ERROR']} ERROR. Reviews without a requirement stay untested."],
            ["Provenance correction","The M7 renderer now derives source wording from saved revision and change metadata. Unknown state stays unknown. No publication status is inferred."],
            ["Source revision",m["revision"]+(" with local changes." if m["changes"] else " with a clean working tree.")]]],
        ["02    Evidence and robustness",[
            ["Benchmark design","S00 uses the original demo. The remaining synthetic variants change names, metadata, file order, mapping context, language and route counts. Expected structural counts are saved before execution. These checks do not estimate mapping accuracy."],
            ["Pooled outcomes",f"Traceable cases {score('trace')} • usable evidence {score('evidence')} • source associations {score('associations')} • reviews with a case {score('reviews')}. Unmatched links have no invented function."],
            ["Metamorphic method",f"Change one input and compare outputs by case ID. Exclude measured duration only. {states.get('PASS',0)} satisfied, {states.get('FAIL',0)} failed, {states.get('ERROR',0)} errors, {states.get('NA',0)} inapplicable. Serialization {score('serialization')}. Repeat {score('repeat')}."],
            ["Case-local containment",f"{score('containment')} error experiments isolated. A compatible test mismatch gives FAIL. Invalid or absent evidence gives ERROR. All normal calls use native observations."],
            ["Contract checks",f"{sum(s['negative'].values())}/{len(s['negative'])} malformed examples rejected at shared boundaries. Invalid input is separate from missing evidence for a valid case." ]]],
        ["03    Measured execution",[
            ["Method","Three warm-ups and 30 measurements per stage and size, perf_counter_ns. Median and nearest-rank p95 (29th sorted trial). The full path is timed directly. Adapter calls include checks. Do not sum overlapping stages."],
            ["Pipeline • milliseconds",slower],
            ["Environment",str(d["env"]["os"])+" • "+d["env"]["arch"]+" • Python "+d["env"]["python"]+". Parsing and validation only. Browser startup, reports, files and network are excluded. No trials timed out or were discarded."],
            ["Interpretation","Stage medians identify where to profile further. Workload size changes both matching costs and generated case counts. Scheduler and CPU load affect the tail. No latency guarantee follows."]]],
        ["04    Reproduction and handover",[
            ["Reproduction","Run t4.integration_research.evaluate and pass its output folder to t4.integration_demo.build. Use the external QA environment for PDF and browser checks. Compare the stable hashes across two runs. See README.md for commands."],
            ["Threats to validity","Self-authored variants share the same policy rules and fictional fixtures. Structural expectations and transformations can share design assumptions. They cannot reveal every semantic error."],
            ["Scope","Public T3 and T4 calls demonstrate local interoperability. The observation model does not measure hardware enforcement. M5 communication is a separate demonstration. No T1 or T2 service was exercised."],
            ["T1 handover","Validate the reviewed Architecture and Sources. Call analyze, check_plan, validate and check_results in order. Persist case IDs, status, evidence and timing. See T1_Integration_Handover.md."],
            ["M9 objectives","Coordinate API and revision tests with T1, check reviewed T2 architecture ingestion and repeat on independent scenarios. Verify storage, UI and exported reports against the same identifiers."]]]]
    table = [["Interfaces","Cases","Min","Median","p95","Max"]]+[
        [x["interfaces"],x["cases"],*[round(x[k],4) for k in ("minimum","median","p95","maximum")]] for x in full]
    overview = [sections[0][1][0],sections[0][1][3],sections[1][1][1],sections[2][1][1],
                ["Limits","Self-authored fictional inputs. Team services and physical systems remain outside this evaluation."]]
    save(dest/"print.json",dict(pages=sections,overview=overview,table=table))
    lines = ["# ThreatForge • M8"]
    for title,items in sections:
        lines.append("## "+title)
        for name,body in items:
            lines.extend(["### "+name,body])
            if name.startswith("Pipeline"):
                rows = ["| "+" | ".join(map(str,r))+" |" for r in table]
                rows.insert(1,"|---|---|---|---|---|---|")
                lines.append("\n".join(rows))
    def write(name,text):
        (dest/("ThreatForge_M8_"+name+".md")).write_text(text,encoding="utf8")
    write("Integration_Report","\n\n".join(lines))
    write("Judge_QA","\n\n".join("### "+q.replace(" | ","\n\n") for q in QA.format(bottleneck=slower).splitlines()))
    write("Demo_Script",f"""# PID 07300 • M8

## 30 seconds
T3 produces requirements. The implemented T4 adapter evaluates fictional observations and returns linked results. {score('completion')} pipelines completed and {score('relations')} applicable transformations held. This measures software behavior within the model.

## 60 seconds
Spend ten seconds each on pipeline replay, matching, Plan and Results, traceability, a controlled exception and the measured timing chart.

## 100 seconds
Use Present. Advance every ten seconds. Introduce the public calls, inspect inputs, explain matching, count reviews, join one case, inspect T4, trace a requirement, reverse case order, demonstrate missing evidence and close with performance limits.

## Contributions
A thin computed boundary, identity-based transformation checks and portable evidence replay.

## Limits
Self-authored inputs, related examples and no field measurements.

## Future directions
Team integration, independent scenario collection and repeatable performance profiling.
""")
    copyfile(T4/"INTEGRATION.md",dest/"T1_Integration_Handover.md")
    (out/"README.md").write_text(README+"\n"+sections[0][1][-1][1]+"\n",encoding="utf8")
