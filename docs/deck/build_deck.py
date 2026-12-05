"""Fill the official Innodata template with the Track 1 Coding Task Factory content.

Keeps every slide's template frame (background with logos, bottom gradient bar) and replaces the
body with native, editable shapes. Usage: python build_deck.py unpacked_dir
"""
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(sys.argv[1])
EMU = 914400
DARK, BLUE, ORANGE, INK, MUTED = "0F1016", "176EB8", "DC8335", "1F2430", "4A5260"
BLUE_T, ORANGE_T, GREY_T, GREEN, GREEN_T, RED_T = "EAF2FA", "FBEFE4", "F3F4F6", "1E7A46", "E6F4EC", "FBE9E7"
HEAD, BODY = "League Spartan", "Arial"
_next_id = [1000]


def nid():
    _next_id[0] += 1
    return _next_id[0]


def emu(v):
    return int(round(v * EMU))


def run(text, size=12, bold=False, color=INK, font=BODY, italic=False, mono=False):
    face = "Courier New" if mono else font
    b = ' b="1"' if bold else ""
    i = ' i="1"' if italic else ""
    return (f'<a:r><a:rPr lang="en-GB" sz="{int(size*100)}"{b}{i} dirty="0"><a:solidFill><a:srgbClr val="{color}"/>'
            f'</a:solidFill><a:latin typeface="{face}"/><a:ea typeface="{face}"/><a:cs typeface="{face}"/>'
            f'<a:sym typeface="{face}"/></a:rPr><a:t>{escape(text)}</a:t></a:r>')


def para(runs, align="l", after=0, bullet=False, line=100):
    bu = ('<a:buSzPct val="100000"/><a:buChar char="•"/>' if bullet else '<a:buNone/>')
    ind = ' marL="171450" indent="-171450"' if bullet else ' marL="0" indent="0"'
    return (f'<a:p><a:pPr{ind} algn="{align}"><a:lnSpc><a:spcPct val="{line*1000}"/></a:lnSpc>'
            f'<a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="{after*100}"/></a:spcAft>{bu}</a:pPr>'
            f'{runs}</a:p>')


def shape(x, y, w, h, paras, fill=None, line=None, geom="rect", anchor="t", inset=0.08, dash=False, name="Text",
          line_w=0.75):
    sid = nid()
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    if line:
        d = '<a:prstDash val="dash"/>' if dash else ""
        line_xml = f'<a:ln w="{int(line_w*12700)}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill>{d}</a:ln>'
    else:
        line_xml = "<a:ln><a:noFill/></a:ln>"
    adj = '<a:avLst><a:gd name="adj" fmla="val 9000"/></a:avLst>' if geom == "roundRect" else "<a:avLst/>"
    ins = emu(inset)
    body = "".join(paras) if paras else para(run("", 10))
    tx = "1" if not fill and not line else "0"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name} {sid}"/><p:cNvSpPr txBox="{tx}"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}">{adj}</a:prstGeom>{fill_xml}{line_xml}</p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{ins}" tIns="{ins}" rIns="{ins}" bIns="{ins}" anchor="{anchor}">'
            f'<a:normAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp>')


def arrow(x, y, w, h, color=MUTED, geom="rightArrow"):
    sid = nid()
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Arrow {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:ln><a:noFill/></a:ln></p:spPr></p:sp>')


def title(text):
    return shape(0.34, 0.55, 9.3, 0.5, [para(run(text, 20, color=DARK, font="League Spartan Medium"))], inset=0.04,
                 name="Title")


def card(x, y, w, h, heading, lines, fill=BLUE_T, accent=BLUE, size=11, head_size=12.5):
    ps = [para(run(heading, head_size, True, accent), after=4)]
    ps += [para(run(t, size, color=INK), after=3) for t in lines]
    return shape(x, y, w, h, ps, fill=fill, geom="roundRect", inset=0.12)


def step(x, y, w, h, num, head, sub, fill=BLUE_T, accent=BLUE, sub_size=9.5):
    ps = [para(run(f"{num}  ", 11, True, accent) + run(head, 11, True, DARK), after=2),
          para(run(sub, sub_size, color=MUTED))]
    return shape(x, y, w, h, ps, fill=fill, geom="roundRect", inset=0.08)


# ---------------------------------------------------------------- slide bodies
def s2():
    out = [title("Brief about the idea")]
    out.append(shape(0.34, 1.1, 9.3, 0.75, [para(
        run("An automated factory that turns ", 14, color=INK) + run("pallets/click at release 8.3.3", 14, True, BLUE)
        + run(" into feature-development tasks in Harbor v0.25 format, each proven by executed tests.",
              14, color=INK), line=110)], inset=0.04))
    steps = [("1", "Ingest", "Pin click 8.3.3; keep only tests that pass 3 untouched runs (1,436 of them)"),
             ("2", "Plan", "Choose different feature changes: task type × change pattern × scope"),
             ("3", "Generate", "Spec with interface contract, reference patch, tests written blind to the patch"),
             ("4", "Prove", "Conditions 1–3 judged per test, 3 fresh runs; any flaky test rejects the task"),
             ("5", "Package", "Harbor task (nop 0.0, oracle 1.0), evidence logs, auditable rejection funnel")]
    w, gap, x0, y = 1.66, 0.25, 0.34, 2.15
    for i, (n, h, s) in enumerate(steps):
        x = x0 + i * (w + gap)
        fill, acc = (ORANGE_T, ORANGE) if n == "4" else (BLUE_T, BLUE)
        out.append(step(x, y, w, 1.55, n, h, s, fill, acc, 10))
        if i < len(steps) - 1:
            out.append(arrow(x + w + 0.04, y + 0.65, 0.17, 0.25))
    out.append(shape(0.34, 4.05, 9.3, 0.55, [para(
        run("Core rule: ", 13, True, ORANGE) + run("AI agents propose and write. Only executed tests decide what ships.",
                                                  13, True, DARK))], fill=GREY_T, geom="roundRect", anchor="ctr",
        inset=0.12))
    return out


def s3():
    out = [title("Opportunity: how it differs, how it solves the problem, and its USP")]
    cards = [
        ("How is it different?", BLUE_T, BLUE, [
            "SWE-bench, SWE-bench Verified and LiveCodeBench are benchmarks: fixed sets of tasks.",
            "We build the factory that keeps producing new, validated feature tasks from a real repository.",
            "Not hard-coded: test adapters already run on all three supplied repositories (Python, TypeScript, C++). The submission targets click."]),
        ("How does it solve the problem?", ORANGE_T, ORANGE, [
            "Every task must pass the organisers' Conditions 1–3, judged test by test, on 3 fresh runs.",
            "A new test that already passes without the feature fails Condition 3, so weak tests are caught.",
            "In Harbor the verifier runs in its own container and drops test-file edits: a cheating agent scores 0."]),
        ("USP: independence and proof", GREEN_T, GREEN, [
            "The test writer never sees the reference patch, so tests check the spec, not one implementation.",
            "Deliberately broken versions of the patch must fail the tests (measured catch rate).",
            "Every rejection is counted in a public funnel; every manual edit is disclosed (target: zero)."]),
    ]
    w, gap = 2.95, 0.225
    for i, (h, fill, acc, lines) in enumerate(cards):
        out.append(card(0.34 + i * (w + gap), 1.15, w, 3.25, h, lines, fill, acc, 10.5, 13))
    return out


def s4():
    out = [title("Features offered by the solution")]
    feats = [
        ("One command", "Pins click 8.3.3 and writes Harbor tasks. Another repository is one registry entry plus a test adapter."),
        ("Planned, measured variation", "A 3-D grid (task type × change pattern × scope). Near-duplicates are rejected by instruction similarity and file overlap."),
        ("Isolated AI agents", "Spec writer with an exact interface contract; Agent A writes the reference patch; Agent B writes tests without seeing it."),
        ("The 3-condition proof", "Every test judged individually on 3 fresh copies of the repository. A test that never ran counts as failed; any flake rejects."),
        ("Test-strength checks", "Planted bugs in the reference patch must fail the tests. A blind agent with only the spec must solve the task, or its failure must be its own."),
        ("Guardrails and audit trail", "Patch guard blocks test tampering; feature work only, no bug fixes; turn and revision limits; HTML report; manual-edit log."),
    ]
    w, h, gx, gy = 2.95, 1.62, 0.225, 0.2
    for i, (head, text) in enumerate(feats):
        r, c = divmod(i, 3)
        fill, acc = [(BLUE_T, BLUE), (ORANGE_T, ORANGE), (GREEN_T, GREEN)][c]
        out.append(card(0.34 + c * (w + gx), 1.15 + r * (h + gy), w, h, head, [text], fill, acc, 10, 12))
    out.append(shape(0.46, 2.15, 2.71, 0.5, [para(run("factory generate --repo click", 8.5, color=DARK, mono=True)),
                                            para(run("  --checkout ./click --n 5", 8.5, color=DARK, mono=True))],
                     fill="FFFFFF", geom="roundRect", inset=0.06))
    return out


def s5():
    out = [title("Process flow: every stage is a gate, every rejection is counted")]
    row1 = [("1", "Ingest + baseline", "pin version, build sandbox, existing tests must pass"),
            ("2", "Variety plan", "type × pattern × scope; reject near-duplicates"),
            ("3", "Spec writer", "requirements + exact interface contract"),
            ("4", "Agent A ∥ Agent B", "reference patch | tests, kept apart")]
    row2 = [("5", "Patch guard", "no edits, deletes or hiding of existing tests"),
            ("6", "Proof C1–C3 × 3", "per test, fresh copies; flaky = reject"),
            ("7", "Strength + blind solve", "planted bugs must fail; spec-only agent must solve"),
            ("8", "Harbor package", "task.toml, instruction.md, environment/, solution/, tests/")]
    w, gap, x0 = 2.05, 0.33, 0.34
    for i, (n, h, s) in enumerate(row1):
        x = x0 + i * (w + gap)
        out.append(step(x, 1.15, w, 0.95, n, h, s))
        if i < 3:
            out.append(arrow(x + w + 0.06, 1.5, 0.21, 0.25))
    out.append(arrow(x0 + 3 * (w + gap) + w / 2 - 0.13, 2.14, 0.26, 0.3, geom="downArrow"))
    for i, (n, h, s) in enumerate(reversed(row2)):
        x = x0 + i * (w + gap)
        fill, acc = (ORANGE_T, ORANGE) if n in ("6", "7") else ((GREEN_T, GREEN) if n == "8" else (BLUE_T, BLUE))
        out.append(step(x, 2.5, w, 0.95, n, h, s, fill, acc))
        if i < 3:
            out.append(arrow(x + w + 0.06, 2.85, 0.21, 0.25, geom="leftArrow"))
    out.append(shape(0.34, 3.7, 9.3, 0.95, [
        para(run("Rejection funnel  ", 12, True, ORANGE) + run(
            "Any gate can reject a candidate. The reason is logged in funnel.json and shown in the report, so judges see "
            "how many tasks were proposed, how many survived each gate, and why the rest were dropped.", 11, color=INK),
            line=110),
        para(run("Accepted tasks only: ", 11, True, DARK) + run(
            "passed Conditions 1–3 on all 3 runs, with zero flaky tests and no manual edits.", 11, color=INK))],
        fill=GREY_T, geom="roundRect", inset=0.12))
    return out


def s6():
    out = [title("Validation evidence: click 8.3.3 in Harbor")]
    out.append(shape(0.34, 1.08, 9.3, 0.3, [para(run("REAL RESULTS · task click.Duration (hand-built gold reference, run through the factory's own pipeline)", 9.5, True, GREEN))], inset=0.02))
    head = ["Check", "Command or method", "Result"]
    rows = [("Baseline (nop)", "harbor run -a nop -k 1 --no-delete -y", "reward 0.0 · feature 0/18 · regression 1,436/1,436"),
            ("Oracle", "harbor run -a oracle -k 1 --no-delete -y", "reward 1.0 · feature 18/18 · regression 1,436/1,436"),
            ("Repeatability", "3 attempts each: nop, oracle", "nop 0.0 on 4 of 4 runs · oracle 1.0 on 4 of 4 runs"),
            ("Cheating agent", "plants conftest.py forcing every test to pass", "reward 0.0 on 3 of 3 runs"),
            ("Conditions 1–3", "3 fresh copies, every test judged by ID", "passed on 3 of 3 runs · 0 flaky"),
            ("Planted bugs", "mutants of the reference patch", "7 of 8 caught · survivor changes only a help label")]
    widths = [1.7, 3.6, 4.0]
    x0, y = 0.34, 1.42
    x = x0
    for h, w in zip(head, widths):
        out.append(shape(x, y, w, 0.36, [para(run(h, 9.5, True, "FFFFFF"))], fill=DARK, anchor="ctr", inset=0.06))
        x += w
    y += 0.36
    for i, row in enumerate(rows):
        x = x0
        fill = BLUE_T if i % 2 == 0 else "FFFFFF"
        for j, (cell, w) in enumerate(zip(row, widths)):
            color = GREEN if j == 2 else INK
            out.append(shape(x, y, w, 0.34, [para(run(cell, 9.5, j != 1, color, mono=(j == 1)))], fill=fill, anchor="ctr", inset=0.06))
            x += w
        y += 0.34
    out.append(shape(0.34, 4.0, 9.3, 0.65, [
        para(run("Honest status  ", 10, True, BLUE) + run(
            "This task is hand-built to calibrate the pipeline and is not counted as factory output. Five tasks generated "
            "by the live pipeline replace it in the final results. The same checks pass for extra zod and jsoncpp tasks.",
            9.5, color=INK), line=105)],
        fill=GREY_T, geom="roundRect", inset=0.1))
    return out


def s7():
    out = [title("Architecture of the proposed solution")]
    out.append(shape(0.34, 1.12, 1.6, 3.5, [
        para(run("INPUT", 9.5, True, MUTED), after=6),
        para(run("Supplied repository", 11, True, DARK), after=2), para(run("git checkout at a pinned commit", 9.5, color=MUTED), after=8),
        para(run("Repository profile", 11, True, DARK), after=2),
        para(run("pinned SHA, test stack, baseline tests that pass 3 untouched runs", 9.5, color=MUTED))],
        fill=GREY_T, geom="roundRect", inset=0.12))
    out.append(arrow(1.99, 2.7, 0.2, 0.28))
    # generation zone
    out.append(shape(2.24, 1.12, 2.55, 3.5, [para(run("GENERATION · AI AGENTS", 9.5, True, BLUE))], fill=BLUE_T,
                     geom="roundRect", inset=0.1))
    for i, (h, s) in enumerate([("Variety planner", "picks distinct grid cells"),
                                ("Spec writer", "instruction.md + interface contract")]):
        out.append(shape(2.36, 1.45 + i * 0.66, 2.31, 0.56, [para(run(h, 10, True, DARK)), para(run(s, 8.5, color=MUTED))],
                         fill="FFFFFF", geom="roundRect", inset=0.06))
    out.append(shape(2.36, 2.8, 1.08, 1.0, [para(run("Agent A", 10, True, DARK)), para(run("reference patch", 8.5, color=MUTED))],
                     fill="FFFFFF", geom="roundRect", inset=0.06))
    out.append(shape(3.59, 2.8, 1.08, 1.0, [para(run("Agent B", 10, True, DARK)), para(run("tests, blind to the patch", 8.5, color=MUTED))],
                     fill="FFFFFF", geom="roundRect", inset=0.06))
    out.append(shape(3.47, 2.75, 0.09, 1.1, [], line=ORANGE, dash=True, line_w=1.5))
    out.append(shape(2.36, 3.9, 2.31, 0.6, [para(run("Isolation wall: Agent B never sees Agent A's code", 8.5, True, ORANGE), align="ctr")],
                     anchor="ctr", inset=0.04))
    out.append(arrow(4.84, 2.7, 0.2, 0.28))
    # verification zone
    out.append(shape(5.09, 1.12, 2.55, 3.5, [para(run("VERIFICATION · DETERMINISTIC", 9.5, True, ORANGE))], fill=ORANGE_T,
                     geom="roundRect", inset=0.1))
    for i, (h, s) in enumerate([("Isolated copies", "fresh per run; Harbor in Docker"),
                                ("Patch guard", "no test edits, deletes or hiding"),
                                ("Proof runner", "Conditions 1–3 per test, × 3 runs"),
                                ("Test strength", "planted bugs must fail; blind solve")]):
        out.append(shape(5.21, 1.45 + i * 0.77, 2.31, 0.67, [para(run(h, 10, True, DARK)), para(run(s, 8.5, color=MUTED))],
                         fill="FFFFFF", geom="roundRect", inset=0.06))
    out.append(arrow(7.69, 2.7, 0.2, 0.28))
    out.append(shape(7.94, 1.12, 1.7, 3.5, [
        para(run("OUTPUT", 9.5, True, GREEN), after=6),
        para(run("Harbor task", 11, True, DARK), after=2),
        *[para(run(f, 8, color=MUTED), after=1) for f in ["task.toml", "instruction.md", "environment/Dockerfile", "solution/solve.sh", "tests/test.sh", "evidence/"]],
        para(run("", 4)),
        para(run("Audit trail", 11, True, DARK), after=2),
        *[para(run(f, 8, color=MUTED), after=1) for f in ["funnel.json", "report/index.html", "manual_", "interventions.json"]]],
        fill=GREEN_T, geom="roundRect", inset=0.12))
    out.append(shape(0.34, 4.67, 9.3, 0.3, [para(run(
        "Across all stages: every Gemini request and response recorded for replay, provenance (model, tokens), max 2 revision rounds.",
        9, italic=True, color=MUTED), align="ctr")], inset=0.02))
    return out


def s8():
    out = [title("Technologies to be used in the solution")]
    rows = [("Core", "Python 3.11+, Pydantic schemas, Typer command line, pinned dependencies (constraints.txt)"),
            ("AI agents", "Gemini via Google AI Studio (google-genai SDK) in our own record/replay tool loop; Claude as an alternative. Claude Code helped build the factory"),
            ("Target", "pallets/click 8.3.3 (c06d2d0) with pytest 9.0.2, as click locks it; adapters also for zod (Vitest) and jsoncpp"),
            ("Execution", "Harbor 0.25 on Docker: images pinned by digest, non-root agent, verifier in a separate container"),
            ("Task format", "Harbor 0.25: task.toml (base_commit, licence), instruction.md, environment/, solution/, tests/ with fail_to_pass.json, pass_to_pass.json"),
            ("Evidence", "Harbor run results, proof.json, strength.json and compressed logs per task, funnel.json, HTML audit report"),
            ("Quality", "GitHub Actions: 47 factory tests (incl. end-to-end generation, byte-identical replay) and harbor lint --select ALL")]
    y = 1.12
    for i, (k, v) in enumerate(rows):
        fill = BLUE_T if i % 2 == 0 else "FFFFFF"
        out.append(shape(0.34, y, 1.7, 0.48, [para(run(k, 11, True, BLUE))], fill=fill, anchor="ctr", inset=0.1))
        out.append(shape(2.04, y, 7.6, 0.48, [para(run(v, 10.5, color=INK))], fill=fill, anchor="ctr", inset=0.1))
        y += 0.5
    return out


def s9():
    out = [title("Estimated implementation cost")]
    out.append(shape(0.34, 1.12, 9.3, 0.62, [para(
        run("Round 1 runs on our own budget: ", 12.5, True, ORANGE)
        + run("model credits come only after qualifying, so generation runs on our own Google AI Studio key.", 12.5, color=INK),
        line=110)], fill=ORANGE_T, geom="roundRect", anchor="ctr", inset=0.12))
    items = [("Cheap checks first", "Deduplication, patch guard and Condition 1 run before any expensive agent step."),
             ("Expensive steps only for survivors", "Planted-bug checks and the blind solve run only after Conditions 1–3 pass."),
             ("Hard limits", "At most 40 agent turns per role and 2 revision rounds; a stopped task is logged as rejected."),
             ("Rate-limit aware", "AI Studio rate limits (HTTP 429) are retried after Google's suggested delay; no work is lost."),
             ("No paid infrastructure", "Runs locally and in GitHub Actions; no hosted service is needed to run or judge the factory."),
             ("Replay costs nothing", "Recorded runs replay with zero API calls, so judges can reproduce results without a key.")]
    w, h, gx, gy = 4.55, 0.82, 0.2, 0.14
    for i, (head, text) in enumerate(items):
        r, c = divmod(i, 2)
        out.append(card(0.34 + c * (w + gx), 1.92 + r * (h + gy), w, h, head, [text], GREY_T, BLUE, 10, 11.5))
    return out


def s10():
    out = [title("What we deliver, mapped to the judging criteria")]
    rows = [("Working & repeatable", "25%", "One command; every task passes Harbor's nop and oracle checks; replay of recorded responses writes identical packages; CI on every push"),
            ("Validity & evidence", "25%", "Per task: Harbor rewards, Conditions 1–3 per test over 3 runs with 9 raw logs, mutation catch rate, cheating-agent check"),
            ("Meaningful variation", "20%", "Variety grid coverage and overlap heatmap; near-duplicates rejected and counted"),
            ("Originality & judgment", "15%", "Patch-blind test writer, blind solve, separate-container verifier, record/replay, public rejection funnel"),
            ("Impact & communication", "15%", "HTML audit report, README, demo video, this deck")]
    out.append(shape(0.34, 1.1, 2.3, 0.34, [para(run("Criterion", 10, True, "FFFFFF"))], fill=DARK, anchor="ctr", inset=0.08))
    out.append(shape(2.64, 1.1, 0.7, 0.34, [para(run("Weight", 10, True, "FFFFFF"))], fill=DARK, anchor="ctr", inset=0.08))
    out.append(shape(3.34, 1.1, 6.3, 0.34, [para(run("Evidence we submit", 10, True, "FFFFFF"))], fill=DARK, anchor="ctr", inset=0.08))
    y = 1.44
    for i, (c, wgt, ev) in enumerate(rows):
        fill = BLUE_T if i % 2 == 0 else "FFFFFF"
        out.append(shape(0.34, y, 2.3, 0.5, [para(run(c, 10.5, True, DARK))], fill=fill, anchor="ctr", inset=0.08))
        out.append(shape(2.64, y, 0.7, 0.5, [para(run(wgt, 10.5, True, ORANGE))], fill=fill, anchor="ctr", inset=0.08))
        out.append(shape(3.34, y, 6.3, 0.5, [para(run(ev, 9.5, color=INK))], fill=fill, anchor="ctr", inset=0.08))
        y += 0.5
    out.append(shape(0.34, 4.1, 9.3, 0.55, [para(
        run("Deliverables: ", 11, True, BLUE) + run(
            "public GitHub repository with runnable source code and docs · sample task packages · audit report · "
            "manual_interventions.json · demo video · this deck", 10.5, color=INK), line=110)],
        fill=GREY_T, geom="roundRect", anchor="ctr", inset=0.12))
    return out


BODIES = {2: s2, 3: s3, 4: s4, 5: s5, 6: s6, 7: s7, 8: s8, 9: s9, 10: s10}


def rebuild(n, new_shapes):
    path = ROOT / "ppt" / "slides" / f"slide{n}.xml"
    xml = path.read_text(encoding="utf-8")
    head, rest = xml.split("<p:spTree>", 1)
    tree, tail = rest.split("</p:spTree>", 1)
    grp = re.match(r"(<p:nvGrpSpPr>.*?</p:grpSpPr>)", tree, re.S).group(1)
    pics = re.findall(r"<p:pic>.*?</p:pic>", tree, re.S)
    bar = [s for s in re.findall(r"<p:sp>.*?</p:sp>", tree, re.S) if "gradFill" in s]
    body = grp + "".join(pics) + "".join(new_shapes) + "".join(bar)
    path.write_text(head + "<p:spTree>" + body + "</p:spTree>" + tail, encoding="utf-8")


def fill_cover():
    path = ROOT / "ppt" / "slides" / "slide1.xml"
    xml = path.read_text(encoding="utf-8")
    values = {"Team Name :": "Playmakers", "Team Leader Name :": "Pranav Pramod Ghadge",
              "Problem Statement :": "Track 1 · Coding Task Factory"}
    for label, value in values.items():
        pattern = re.compile(r"(<a:r>((?:(?!</a:r>).)*?)<a:t>" + re.escape(label) + r"</a:t></a:r>)", re.S)
        m = pattern.search(xml)
        assert m, label
        rpr = m.group(2)
        xml = xml.replace(m.group(1), m.group(1) + "<a:r>" + rpr + "<a:t> " + escape(value) + "</a:t></a:r>", 1)
    path.write_text(xml, encoding="utf-8")


fill_cover()
for n, fn in BODIES.items():
    rebuild(n, fn())
print("ok")
