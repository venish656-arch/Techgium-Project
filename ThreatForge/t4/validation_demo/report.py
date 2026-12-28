"""Produce narrative sections shared by the Markdown and print reports."""
from pathlib import Path
from ..validation_research.evaluate import save

QUESTIONS = """What does M7 add? | It compares independent M6 readings with T3 requirements and explains the resulting verdict.
Why 729 profiles? | Each of six cases has three possible evidence categories. Three to the sixth power is 729.
Why 4,374 classifications? | Each profile contributes six linked case results.
Why 8,748 directed changes? | Each profile has six positions and two alternatives per position. Reverse directions count separately.
How does ERROR differ from FAIL? | ERROR lacks usable evidence. FAIL requires an available but different observation.
How do you avoid copying expectations? | The native reader receives an isolated condition selected by kind. The comparator evaluates the requirement afterward.
How independent is the reference? | A fixed table supplies labels without invoking the comparator. It shares the specification and authorship.
What does agreement establish? | Consistency for enumerated categories only. It cannot estimate field performance.
Why limit the claim? | Inputs are fictional, related and deliberately balanced. They do not measure real-world prevalence.
How do you trace a decision? | Case ID links the reading to its requirement and review. The review links the interface and optional source association.
How are side effects checked? | For each one-position transition we compare all case IDs, verdicts and normalized evidence.
Is restoration remediation? | It replays baseline observations. No deployed system changes.
Why is the adapter mock? | M7 tests the internal engine separately. The planned public handoff belongs to M8.
What would field evaluation require? | Independent evidence, authorized environments, safety oversight and a separate evaluation protocol."""


def provenance(manifest):
    """Use only the saved run, never the renderer's current checkout."""
    import re
    revision = manifest.get("revision")
    changes = manifest.get("changes")
    if (not isinstance(revision, str) or not re.fullmatch(r"[0-9a-fA-F]{7,64}", revision)
            or not isinstance(changes, list)):
        return "Source revision information was unavailable during this execution."
    if changes:
        return f"This evidence was generated from revision {revision} with local source changes present."
    return f"This evidence was generated from committed revision {revision} with a clean working tree."


def reports(out, payload, manifest):
    dest = out/"reports"
    s, times = payload["summary"], payload["timing"]
    i, n = s["isolation"], s["native"]
    mixed = [payload["bank"][j] for j in payload["profiles"]["120010"]]
    after = payload["restored"]
    changed = [r["id"] for r in mixed if r["status"] != after[r["id"]]["status"]]
    pages = [
        ["01   /   Requirements into evidence", [
            ["Executive summary", f"{s['agreement']} of {s['classifications']} synthetic classifications agreed with the reference. {s['exact']} of {s['profiles']} complete profiles agreed."],
            ["Problem and objective", "An unavailable observation can be mistaken for a failed requirement. We check that each independently acquired observation yields one explainable, contract-valid result."],
            ["Architecture", "M5 records fictional communication. M6 computes isolated Boolean observations. M7 compares them against a T3 plan. Communication is outside the comparison. The T4 public adapter remains mock."],
            ["Native baseline", f"{n['planned']} planned • {n['returned']} returned • {n['PASS']} PASS • {n['FAIL']} FAIL • {n['ERROR']} ERROR. The plan comes from static inspection of the supplied fictional source."],
            ["Traceability", f"{s['traceable']}/{n['planned']} cases have required links. {s['mapped']} have source associations. {sum(not x['cases'] for x in payload['links'].values())} reviews lack cases. Function references provide context only."],
            ["Verdict semantics", "A usable observation that equals the expectation passes. A difference fails. ERROR leaves the requirement unresolved. Each case carries the relevant Boolean flag, origin and reasoning."]]],
        ["02   /   Controlled observations", [
            ["Independent labels", "For REJECT the three observations are REJECT, ACCEPT and unavailable. For LOCKED they are LOCKED, UNLOCKED and unavailable. The fixed labels are PASS, FAIL and ERROR respectively."],
            ["Finite experiment", f"Three choices across six positions give {s['profiles']} profiles. This includes single, double, triple and six replacements, isolated errors and mixed cases. {s['contract_valid']} passed shared validation."],
            ["Confusion matrix", "Rows are reference labels. Columns are computed verdicts. Both use PASS, FAIL, ERROR order."],
            ["Unexpected classifications", str(s["unexpected"])+f". Missing results {s['missing']}. Duplicates {s['duplicates']}."],
            ["Reference restoration", "P120010 changes "+", ".join(changed)+f". {len(mixed)-len(changed)} unchanged. Restored results match native evidence: {s['restored']}. This replays reference evidence only."],
            ["Structural checks", f"{sum(s['structural'].values())}/{len(s['structural'])} checks succeeded including empty plans, repeated kinds, reordering, invalid readings and rejected IDs."]]],
        ["03   /   Isolation and repeatability", [
            ["Method", "Change one case to either of its two alternatives. Compare all verdicts and evidence by case ID, excluding only case timing."],
            ["Verdict isolation", f"{i['correct']}/{i['directed']} transitions changed only the intended result and evidence. Reverse directions share a pair, leaving {i['unique']} unique pairs. Rows identify changed inputs and columns identify changed verdicts."],
            ["Cross-case effects", f"{i['missing']} intended changes missing. {i['unrelated']} unrelated verdict changes. {i['unstable']} unrelated evidence changes."],
            ["Repeatability", f"{sum(s['repeat']['trials'])}/5 deterministic repetitions matched. Shuffled order with seed 7307 matched: {s['repeat']['shuffle']}."],
            ["Metric boundaries", "Completeness uses returned planned IDs. Coverage includes conclusive results divided by planned cases. Satisfaction divides PASS by PASS plus FAIL. A zero denominator is undefined."]]],
        ["04   /   Performance and scope", [
            ["Elapsed milliseconds", "perf_counter_ns measured 30 trials after three warm-ups per size. Complete validation includes contract checks. Acquisition, comparison and evidence are separate microbenchmarks. Never sum the stages."],
            ["Threats to validity", "The finite profiles are related. Their balanced labels do not estimate occurrence rates. The independent table and engine share the same specification and authorship."],
            ["Limitations", "No hardware, deployed controls or external evaluation. Timings depend on the local environment. No latency guarantee follows."],
            ["Future work", "M8 can delegate public validation to the internal engine. M9 can evaluate end-to-end integration. Independent labelled scenarios would provide a further check."],
            ["Reproduction", "Run t4.validation_research.evaluate, pass its directory to t4.validation_demo.build and run validation_demo/qa.py with the QA environment. See README.md for commands and the manifest for hashes."],
            ["Source state", provenance(manifest)]]]]
    tables = {"Confusion matrix":[["Reference",*s["labels"]], *[[k,*r] for k,r in zip(s["labels"],s["confusion"])]],
              "Verdict isolation":[["Input",*s["ids"]], *[[k,*r] for k,r in zip(s["ids"],i["matrix"])]],
              "Elapsed milliseconds":[["Cases","Min","Median","p95","Max"], *[[r["size"],*[round(r[k],4) for k in ("minimum","median","p95","maximum")]] for r in times if r["stage"]=="complete"]]}
    save(dest/"print.json",dict(pages=pages,tables=tables))
    lines = ["# ThreatForge • M7 validation"]
    for title, sections in pages:
        lines.append("## "+title)
        for heading, body in sections:
            lines.extend(["### "+heading,body])
            if heading in tables:
                rows = ["| "+" | ".join(map(str,r))+" |" for r in tables[heading]]
                rows.insert(1,"|"+"---|"*len(tables[heading][0]))
                lines.append("\n".join(rows))
    def write(name, text):
        (dest/("ThreatForge_M7_"+name+".md")).write_text(text,encoding="utf8")
    write("Validation_Report","\n\n".join(lines))
    write("Judge_QA","\n\n".join("### "+q.replace(" | ","\n\n") for q in QUESTIONS.splitlines()))
    write("Demo_Script",f"""# TECHgium • PID 07300

## 30 seconds
ThreatForge links design requirements to independent fictional observations. M7 explains agreement, difference and unavailable evidence. Across {s['profiles']} profiles, {s['agreement']} of {s['classifications']} classifications agreed with the fixed table. These are synthetic consistency measurements.

## 60 seconds
Spend ten seconds each on the native plan, a single replacement, its explanation, an unavailable reading, restoration and the isolation matrix. Point out the difference between missing evidence and a mismatch.

## 100 seconds
Press Present and advance every ten seconds. Introduce the offline scope. Read the T3 requirement beside its M6 reading. Explain coverage. Change one synthetic observation. Inspect the FAIL reasoning. Follow the highlighted review link. Switch to missing evidence and explain ERROR. Restore the reference profile. Read the two matrix diagonals. Close with repeatability and limitations.

## Contributions
Case-linked explanations, finite comparator verification and offline evidence replay.

## Limits
Fictional labels, related profiles and no external assurance.

## Future directions
Public adapter integration, end-to-end workflow evaluation and independently curated examples.
""")
    readme = Path(__file__).parents[1]/"validation_research/README.md"
    text = readme.read_text(encoding="utf8").replace(
        "The manifest records the parent revision, uncommitted paths and source hashes. "
        "The parent alone does not contain M7.",
        "See the recorded revision, working tree changes and source hashes in the run manifest.")
    (out/"README.md").write_text(text+"\n"+provenance(manifest)+"\n",encoding="utf8")
