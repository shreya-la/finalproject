"""Web dashboard: a guided, step-by-step walk through the analysis.

Start it with:  streamlit run dashboard/app.py
"""

import io
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for entry in (str(ROOT), str(ROOT / "dashboard")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import explain
import ui
from qsmf import benchmark, pipeline, solvers
from qsmf.fetch import FetchError, fetch_github, safe_extract
from qsmf.risk import level

st.set_page_config(page_title="Quantum-Safe Migration", page_icon=":material/shield_lock:", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(ui.CSS, unsafe_allow_html=True)

LEGACY, MIGRATED = ROOT / "sample_app" / "legacy", ROOT / "sample_app" / "migrated"
SAMPLES = {"Before migration (RSA and ECC)": LEGACY, "After migration (post-quantum)": MIGRATED}
SAMPLE_TITLES = {LEGACY: "Sample file-transfer app, before migration",
                 MIGRATED: "Sample file-transfer app, after migration"}
STEPS = ["Start", "1 Scan", "2 Risk", "3 Replace", "4 Plan", "5 Solvers", "6 Before and after", "Summary"]
CLASSICAL = ["Exact", "Greedy", "Simulated annealing"]
HOSTED = bool(os.environ.get("QSMF_HOSTED"))   # on a public server the local-folder option is hidden
SOURCES = ["Sample app", "GitHub link", "Zip file"] + ([] if HOSTED else ["Folder"])
PAIR = {"Before": ui.RED, "After": ui.TEAL}
MAX_LISTED = 80   # above this, long lists are shown as tables

ss = st.session_state
if ss.get("nav") is None:                       # first run, or the current step was clicked again
    ss.nav = ss.get("last_nav", STEPS[0])
ss.last_nav = ss.nav
ss.setdefault("project", (str(LEGACY), SAMPLE_TITLES[LEGACY]))
ss.setdefault("overrides", {})
ss.setdefault("settings", {"phases": 3, "w_risk": 1.0, "w_balance": 1.0, "solvers": list(CLASSICAL)})
ss.setdefault("kind", "Sample app")


@st.cache_resource(max_entries=8, show_spinner="Scanning the project...")
def load(path, overrides_json):
    return pipeline.analyze(path, json.loads(overrides_json))


def html(text):
    st.markdown(text, unsafe_allow_html=True)


def decades(fig):
    """Log axes: label whole powers of ten only."""
    return fig.update_yaxes(dtick=1)


def go_to(index):
    ss.nav = STEPS[index]


def nav_buttons(index, ready=True):
    """Back and Next at the foot of each step."""
    html('<hr class="q-rule">')
    if index == 0:
        forward, _ = st.columns([2, 6])
    else:
        back, forward, _ = st.columns([1, 2, 5])
    if index > 0:
        back.button("Back", on_click=go_to, args=(index - 1,), width="stretch", key=f"back{index}")
    if index < len(STEPS) - 1:
        name = STEPS[index + 1].lstrip("0123456789 ")
        forward.button(f"Next: {name}", type="primary", on_click=go_to, args=(index + 1,), width="stretch",
                       disabled=not ready, key=f"next{index}")


@st.dialog("Glossary", width="large")
def glossary():
    html(ui.glossary_html(explain.GLOSSARY))


def ensure_plan(analysis):
    """Build the plan with the classical solvers whenever the project or the settings change."""
    if not any(c.risk > 0 for c in analysis.components):
        return None
    s = ss.settings
    key = (ss.project[0], json.dumps(ss.overrides, sort_keys=True), s["phases"], s["w_risk"], s["w_balance"],
           tuple(s["solvers"]))
    if ss.get("plan_key") != key or analysis.model is None or not analysis.results:
        with st.spinner("Optimising the migration order..."):
            pipeline.plan(analysis, phases=s["phases"], use=s["solvers"] or ["Simulated annealing"],
                          w_risk=s["w_risk"], w_balance=s["w_balance"])
        ss.plan_key = key
    return analysis


def solver_table(done):
    return pd.DataFrame([{
        "Solver": r.solver, "Energy": round(r.energy, 4), "Valid plan": r.feasible,
        "Rules broken": done.model.violations(r.assignment) if -1 not in r.assignment else None,
        "Time (s)": max(round(r.seconds, 4), 0.0001),
    } for r in done.results.values()])


# ------------------------------------------------------------------- header
left, right = st.columns([6, 1], vertical_alignment="center")
with left:
    html('<p class="q-brand">Quantum-safe migration planner<span>for Python projects</span></p>')
if right.button("Glossary", icon=":material/menu_book:", width="stretch"):
    glossary()
st.segmented_control("Steps", STEPS, key="nav", label_visibility="collapsed")
step = STEPS.index(ss.nav) if ss.nav in STEPS else 0

# ---------------------------------------------------------------- 0 start
if step == 0:
    html('<p class="q-hero">Find and replace the encryption a quantum computer can break</p>')
    html(ui.intro())
    st.subheader("Choose a project")
    kind = st.segmented_control("Where is the project?", SOURCES, default=ss.kind) or ss.kind
    ss.kind = kind
    project = None
    if kind == "Sample app":
        names = list(SAMPLES)
        current = MIGRATED if ss.project and ss.project[0] == str(MIGRATED) else LEGACY
        pick = st.radio("Version", names, index=list(SAMPLES.values()).index(current), horizontal=True,
                        label_visibility="collapsed")
        project = (str(SAMPLES[pick]), SAMPLE_TITLES[SAMPLES[pick]])
        html('<p class="q-note">A small secure file-transfer app included with this tool, in two versions. '
             'It works without internet.</p>')
    elif kind == "GitHub link":
        with st.form("github_form", border=False):
            a, b = st.columns([5, 1], vertical_alignment="bottom")
            url = a.text_input("Public GitHub repository", placeholder="https://github.com/owner/repository")
            submitted = b.form_submit_button("Download", width="stretch")
        if submitted and url.strip():
            try:
                with st.spinner("Downloading from GitHub..."):
                    folder, name = fetch_github(url)
                ss.gh_project = (str(folder), name)
            except FetchError as exc:
                ss.pop("gh_project", None)
                st.error(str(exc))
        project = ss.get("gh_project")
        html('<p class="q-note">Paste the link to any public repository that contains Python code. Only the '
             'source archive is downloaded; nothing from it is run.</p>')
    elif kind == "Folder":
        typed = st.text_input("Folder on this computer", value=ss.get("folder_text", ""),
                              placeholder=r"C:\projects\my_app")
        ss.folder_text = typed
        if typed.strip():
            if Path(typed.strip()).is_dir():
                project = (typed.strip(), typed.strip())
            else:
                st.error(f"Folder not found: {typed.strip()}. Check the path and try again.")
    else:
        uploaded = st.file_uploader("Zip of a Python project", type="zip")
        if uploaded and ss.get("zip_name") != uploaded.name:
            folder = tempfile.mkdtemp(prefix="qsmf_")
            try:
                safe_extract(zipfile.ZipFile(io.BytesIO(uploaded.getvalue())), folder)
                ss.zip_name, ss.zip_dir = uploaded.name, folder
            except (FetchError, zipfile.BadZipFile) as exc:
                st.error(f"Could not open that zip file. {exc}")
        if ss.get("zip_dir"):
            project = (ss.zip_dir, ss.zip_name)
    ss.project = project
    if project:
        st.success(f"Ready to analyse: {project[1]}", icon=":material/check_circle:")
    nav_buttons(0, ready=bool(project))
    st.stop()

# -------------------------------------------- everything below needs a project
before, after = load(str(LEGACY), "{}"), load(str(MIGRATED), "{}")
analysis = None
if ss.project:
    if ss.get("target") != ss.project[0]:
        ss.target, ss.overrides = ss.project[0], {}
    analysis = load(ss.project[0], json.dumps(ss.overrides, sort_keys=True))
if analysis is None and step != 6:
    st.info("Choose a project on the Start step first.")
    nav_buttons(step, ready=False)
    st.stop()

if analysis is not None:
    title = ss.project[1]
    scan = analysis.scan
    findings = pd.DataFrame([f.to_dict() for f in scan.findings])
    crypto = [f for f in scan.findings if f.source != "dependency"]
    todo = sum(c.risk > 0 for c in analysis.components)
    recs = analysis.recommendations + analysis.other_recommendations
    rec_table = pd.DataFrame([{
        "File": r.finding.file, "Line": r.finding.line, "Current": r.finding.algorithm,
        "Used for": r.finding.usage, "Replace with": r.replacement, "Standard": r.standard, "Why": r.reason,
    } for r in recs])
    comp_table = pd.DataFrame([{
        "Module": c.name, "Sensitivity": c.sensitivity, "Exposure": c.exposure, "Risk": c.risk,
        "Level": level(c.risk), "Effort (days)": c.effort, "Vulnerable uses": len(c.vulnerable_findings),
        "Must follow": ", ".join(c.depends_on) or "-",
    } for c in analysis.components])
    if step not in (1, 6, 7):   # steps 1 and Summary show the full band; step 6 is about the sample app
        html(ui.project_strip(title, analysis.readiness))


def band():
    html(ui.summary_band(analysis.readiness, scan.files_scanned, len(crypto), sum(f.vulnerable for f in crypto),
                         todo, scan.findings))


# ------------------------------------------------------------------- 1 scan
if step == 1:
    html(ui.step_header(1, 6, "Find the cryptography",
                        "Every Python file, certificate and key file in the project is read, and each place that "
                        "uses cryptography is listed. Each usage is then classified by what a quantum computer "
                        "would do to it: break it, weaken it, or nothing."))
    st.subheader(title)
    band()
    html(ui.meaning(explain.scan_meaning(analysis)))
    if crypto:
        frame = findings[findings["source"] != "dependency"].copy()
        frame["Threat"] = frame["threat"].map(ui.THREAT_LABEL)
        colours = {ui.THREAT_LABEL[k]: v for k, v in ui.THREAT_COLOUR.items()}
        with st.expander("Which algorithms, and what they are used for"):
            a, b = st.columns([3, 2])
            counts = frame.groupby(["algorithm", "Threat"]).size().reset_index(name="Uses")
            a.plotly_chart(px.bar(counts, x="Uses", y="algorithm", color="Threat", orientation="h",
                                  color_discrete_map=colours, title="Algorithms found", labels={"algorithm": ""},
                                  height=max(300, 34 * counts["algorithm"].nunique() + 110))
                           .update_yaxes(categoryorder="total ascending").update_xaxes(tickformat="d"),
                           width="stretch")
            usage = frame.groupby(["usage", "Threat"]).size().reset_index(name="Uses")
            b.plotly_chart(px.bar(usage, x="Uses", y="usage", color="Threat", orientation="h",
                                  color_discrete_map=colours, title="What the cryptography is used for",
                                  labels={"usage": ""}).update_layout(showlegend=False)
                           .update_yaxes(categoryorder="total ascending").update_xaxes(tickformat="d"),
                           width="stretch")
        with st.expander(f"Full inventory: every usage with file and line ({len(frame)})"):
            only = st.toggle("Show only quantum-vulnerable usages", value=False)
            view = frame[frame["vulnerable"]] if only else frame
            st.dataframe(
                view[["file", "line", "algorithm", "usage", "key_size", "Threat", "detail"]].rename(columns={
                    "file": "File", "line": "Line", "algorithm": "Algorithm", "usage": "Used for",
                    "key_size": "Key size", "detail": "Code"}),
                width="stretch", hide_index=True)
            a, b, _ = st.columns([1, 1, 3])
            a.download_button("Download CSV", findings.to_csv(index=False), "crypto_inventory.csv", width="stretch")
            b.download_button("Download JSON", json.dumps([f.to_dict() for f in scan.findings], indent=2),
                              "crypto_inventory.json", width="stretch")
    libraries = [f for f in scan.findings if f.source == "dependency"]
    if libraries:
        with st.expander(f"Libraries to review ({len(libraries)})"):
            st.dataframe(pd.DataFrame([{"File": f.file, "Line": f.line, "Note": f.detail} for f in libraries]),
                         width="stretch", hide_index=True)
    if scan.skipped:
        with st.expander(f"Files that could not be read ({len(scan.skipped)})"):
            st.dataframe(pd.DataFrame(scan.skipped, columns=["File", "Reason"]), width="stretch", hide_index=True)

# ------------------------------------------------------------------- 2 risk
elif step == 2:
    html(ui.step_header(2, 6, "Score the risk",
                        "Not every weakness is equally urgent. Each module that uses cryptography gets a risk "
                        "score from 0 to 100, from how broken its algorithms are, how sensitive its data is, and "
                        "how exposed it is to the outside."))
    comps = analysis.components
    if not comps:
        st.info("No Python modules with cryptography were found, so there is nothing to score.")
    else:
        a, b = st.columns(2)
        ranked = comp_table.sort_values("Risk").tail(25)
        height = max(320, 30 * len(ranked) + 110)
        a.plotly_chart(px.bar(ranked, x="Risk", y="Module", orientation="h", color="Level",
                              color_discrete_map=ui.LEVEL_COLOUR, range_x=[0, 100], labels={"Module": ""},
                              title="Risk per module", height=height), width="stretch")
        g = nx.DiGraph()
        g.add_nodes_from(c.name for c in comps)
        g.add_edges_from((c.name, d) for c in comps for d in c.depends_on)
        pos = nx.spring_layout(g, seed=3, k=1.4) if g.number_of_nodes() > 1 else {n: (0, 0) for n in g}
        fig = go.Figure()
        for u, v in g.edges:
            fig.add_annotation(x=pos[v][0], y=pos[v][1], ax=pos[u][0], ay=pos[u][1], xref="x", yref="y",
                               axref="x", ayref="y", arrowhead=3, arrowwidth=1.4, arrowcolor="#9AA3C0", standoff=15,
                               startstandoff=15)
        risk_of = {c.name: c.risk for c in comps}
        fig.add_trace(go.Scatter(
            x=[pos[n][0] for n in g], y=[pos[n][1] for n in g], mode="markers+text",
            text=[Path(n).name for n in g], textposition="top center", hovertext=list(g), hoverinfo="text",
            marker=dict(size=24, color=[ui.LEVEL_COLOUR[level(risk_of[n])] for n in g],
                        line=dict(width=2, color=ui.SURFACE))))
        fig.update_layout(title="Which module must wait for which (arrow points to what goes first)",
                          showlegend=False, xaxis_visible=False, yaxis_visible=False, height=height)
        fig.update_xaxes(range=[-1.5, 1.5])
        fig.update_yaxes(range=[-1.35, 1.45])
        b.plotly_chart(fig, width="stretch")
        html(ui.meaning(explain.risk_meaning(comps)))
        with st.expander("Adjust sensitivity and exposure, and see the numbers"):
            html('<p class="q-note">Sensitivity (how secret the data is) and exposure (how reachable the module '
                 'is) run from 1 low to 3 high. They are estimated from file names. Correct them here and '
                 'every later step updates.</p>')
            edited = st.data_editor(
                comp_table, hide_index=True, width="stretch", key=f"ctx_{ss.project[0]}",
                disabled=["Module", "Risk", "Level", "Effort (days)", "Vulnerable uses", "Must follow"],
                column_config={
                    "Sensitivity": st.column_config.NumberColumn(min_value=1, max_value=3, step=1),
                    "Exposure": st.column_config.NumberColumn(min_value=1, max_value=3, step=1),
                    "Risk": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f",
                                                            help=explain.tip("Risk score")),
                })
            new = {r["Module"]: {"sensitivity": int(r["Sensitivity"]), "exposure": int(r["Exposure"])}
                   for _, r in edited.iterrows()}
            if new != {c.name: {"sensitivity": c.sensitivity, "exposure": c.exposure} for c in comps}:
                ss.overrides = new
                st.rerun()

# ---------------------------------------------------------------- 3 replace
elif step == 3:
    html(ui.step_header(3, 6, "Choose the replacements",
                        "Each vulnerable algorithm is matched to its replacement from the post-quantum standards "
                        "that NIST published in 2024. The choice depends on what the algorithm is used for and "
                        "how sensitive the module is."))
    if not recs:
        st.success("Nothing to replace: every algorithm found is quantum-safe.")
    else:
        html(ui.swap_summary(recs))
        html(ui.meaning(explain.replace_meaning(recs)))
        with st.expander(f"Every replacement, with file, line and reason ({len(recs)})"):
            if len(recs) <= MAX_LISTED:
                html(ui.replacement_list(recs))
            else:
                st.dataframe(rec_table, width="stretch", hide_index=True)
            st.write("")
            st.download_button("Download replacements (CSV)", rec_table.to_csv(index=False), "replacements.csv")

# ------------------------------------------------------------------- 4 plan
elif step == 4:
    html(ui.step_header(4, 6, "Plan the migration order",
                        "Everything cannot change at once, so the modules are split into phases. A good plan fixes "
                        "the riskiest modules first, never migrates a module before the ones it depends on, and "
                        "spreads the work evenly. Finding the best split is an optimisation problem, written "
                        "here in a form called QUBO."))
    if todo == 0:
        st.success("Nothing to plan: no module needs migrating.")
    else:
        s = ss.settings
        with st.expander("Advanced settings"):
            a, b, c = st.columns(3)
            s["phases"] = a.slider("Number of phases", 2, 4, s["phases"], help=explain.tip("Migration phase"))
            s["w_risk"] = b.slider("Priority: fix risky modules early", 0.0, 3.0, s["w_risk"], 0.25,
                                   help="Higher values push high-risk modules into earlier phases.")
            s["w_balance"] = c.slider("Priority: equal workload per phase", 0.0, 3.0, s["w_balance"], 0.25,
                                      help="Higher values even out the person-days across phases.")
            s["solvers"] = st.multiselect("Classical solvers to run", CLASSICAL, default=s["solvers"],
                                          help="QAOA, the quantum solver, is run separately in step 5.")
        done = ensure_plan(analysis)
        for note in done.notices:
            st.info(note)
        best = pipeline.best_result(done)
        if best is None:
            st.error("No solver produced a valid plan. Open Advanced settings and select Simulated annealing.")
        else:
            model = done.model
            html(ui.phase_lanes(model, best.assignment, level))
            html(ui.meaning(explain.plan_meaning(model, best)))
            rows = pd.DataFrame(pipeline.plan_table(model, best))
            with st.expander("Plan as a table"):
                st.dataframe(rows, width="stretch", hide_index=True)
                st.download_button("Download plan (CSV)", rows.to_csv(index=False), "migration_plan.csv")
            with st.expander("The QUBO behind this plan"):
                st.write(f"{model.n} modules x {model.phases} phases = {model.num_vars} yes/no decisions, "
                         f"{len(model.deps)} dependency rules. This plan comes from the {best.solver} solver and "
                         f"has energy {best.energy:.4f}; lower is better.")
                if model.num_vars <= 60:
                    labels = [f"{Path(n).stem} P{p + 1}" for n in model.names for p in range(model.phases)]
                    st.plotly_chart(px.imshow(model.Q, x=labels, y=labels, color_continuous_scale="RdBu_r",
                                              color_continuous_midpoint=0, height=560,
                                              title="QUBO matrix: the cost of each decision and each pair of "
                                                    "decisions"), width="stretch")
                else:
                    st.caption("The matrix is too large to draw for this project.")

# ---------------------------------------------------------------- 5 solvers
elif step == 5:
    html(ui.step_header(5, 6, "Compare the solvers",
                        "The same planning problem is solved several ways. Exact search tries every plan and is "
                        "the reference. Greedy is what a person would do by hand. Simulated annealing is a "
                        "standard classical optimiser. QAOA is a quantum algorithm, run here on a simulated "
                        "quantum computer."))
    done = ensure_plan(analysis) if todo else None
    if done is None:
        st.success("Nothing to solve: no module needs migrating.")
    else:
        model = done.model
        qubits = model.num_vars
        if "QAOA" not in done.results:
            a, b = st.columns([2, 3], vertical_alignment="bottom")
            layers = a.slider("QAOA circuit layers", 1, 3, 2,
                              help="More layers can give better answers but take longer to simulate.")
            if qubits > solvers.MAX_QAOA_QUBITS:
                st.info(f"This plan needs {qubits} qubits ({model.n} modules x {model.phases} phases). The "
                        f"simulator handles up to {solvers.MAX_QAOA_QUBITS}, so QAOA cannot run here. Reduce the "
                        "number of phases in step 4 to try it; the classical solvers are unaffected.")
            elif b.button(f"Run QAOA on the quantum simulator ({qubits} qubits)", type="primary"):
                with st.spinner("Simulating the quantum circuit. This can take up to a minute..."):
                    pipeline.run_solver(done, "QAOA", qaoa_layers=layers)
                st.rerun()
        table = solver_table(done)
        st.dataframe(table, width="stretch", hide_index=True, column_config={
            "Energy": st.column_config.NumberColumn(help=explain.tip("Energy"), format="%.4f")})
        a, b = st.columns(2)
        a.plotly_chart(px.bar(table, x="Solver", y="Energy", labels={"Solver": ""}, text_auto=".3f",
                              title="Plan energy (lower is better)"), width="stretch")
        b.plotly_chart(decades(px.bar(table, x="Solver", y="Time (s)", log_y=True, labels={"Solver": ""},
                                      title="Run time in seconds (log scale)")), width="stretch")
        qaoa = done.results.get("QAOA")
        if qaoa:
            i = qaoa.info
            st.subheader("Inside the QAOA run")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Qubits", i["qubits"], help=explain.tip("Qubit"))
            c2.metric("Approximation ratio", f"{i['approximation_ratio']:.3f}",
                      help=explain.tip("Approximation ratio"))
            c3.metric("Chance of measuring the best plan", f"{100 * i['p_optimal']:.2f}%",
                      help="If the circuit were measured once, how often the result would be the best plan.")
            c4.metric("Chance of measuring a valid plan", f"{100 * i['p_feasible']:.1f}%",
                      help="How often a single measurement gives a plan that breaks no rule.")
            if i["qubits"] <= 12:
                with st.expander("The QAOA circuit, one layer"):
                    qc, _, _ = solvers.qaoa_circuit(model, 1)
                    st.code(str(qc.draw(output="text", fold=130)), language=None)
        html(ui.meaning(explain.solver_meaning(done.results)))

# ------------------------------------------------------- 6 before and after
elif step == 6:
    html(ui.step_header(6, 6, "Check the result of migrating",
                        "Does migration work, and what does it cost? The sample file-transfer app included with "
                        "this tool exists in two versions with identical structure: one on RSA and elliptic "
                        "curves, one migrated to ML-KEM and ML-DSA. Both are scanned and timed here."))
    html(ui.compare_strips([
        ("Before", before.scan.findings, before.readiness, sum(f.vulnerable for f in before.scan.findings)),
        ("After", after.scan.findings, after.readiness, sum(f.vulnerable for f in after.scan.findings)),
    ]))
    st.write("")
    a, b = st.columns([2, 3], vertical_alignment="bottom")
    repeat = a.slider("Repetitions per measurement", 5, 50, 15, 5,
                      help="Each operation is timed this many times and the middle value is reported.")
    if b.button("Measure speed and size on this computer", type="primary"):
        with st.spinner("Measuring RSA, ECC, ML-KEM, ML-DSA and SLH-DSA..."):
            ss.bench = (
                pd.DataFrame(benchmark.kem_benchmarks(repeat) + benchmark.signature_benchmarks(repeat)),
                pd.DataFrame(benchmark.application_benchmark(repeat=max(5, repeat // 2))),
            )
    app = None
    if "bench" in ss:
        algos, app = ss.bench
        app = app.assign(Version=["Before", "After"])
        melted = app.melt(id_vars="Version", value_vars=["Identity keygen (ms)", "Send (ms)", "Receive (ms)"],
                          var_name="Operation", value_name="Time (ms)")
        a, b = st.columns(2)
        a.plotly_chart(decades(px.bar(melted, x="Operation", y="Time (ms)", color="Version", barmode="group",
                                      log_y=True, color_discrete_map=PAIR, labels={"Operation": ""},
                                      title="Sample app, 256 KB transfer: time in ms (log scale)")),
                       width="stretch")
        b.plotly_chart(px.bar(app, x="Version", y="Crypto overhead (bytes)", color="Version", text_auto=True,
                              color_discrete_map=PAIR, labels={"Version": ""},
                              title="Bytes added to each transfer").update_layout(showlegend=False),
                       width="stretch")
    html(ui.meaning(explain.after_meaning(before, after, app)))
    if app is not None:
        with st.expander("Sample app measurements as a table"):
            st.dataframe(app, width="stretch", hide_index=True)
        with st.expander("Algorithm by algorithm: RSA, ECC, ML-KEM, ML-DSA, SLH-DSA"):
            for kind in ("Key establishment", "Signature"):
                part = algos[algos["Type"] == kind]
                t = part.melt(id_vars=["Algorithm"], var_name="Operation", value_name="Time (ms)",
                              value_vars=["Keygen (ms)", "Encapsulate / Sign (ms)", "Decapsulate / Verify (ms)"])
                z = part.melt(id_vars=["Algorithm"], var_name="Item", value_name="Bytes",
                              value_vars=["Public key (bytes)", "Ciphertext / Signature (bytes)"])
                a, b = st.columns(2)
                a.plotly_chart(decades(px.bar(t, x="Algorithm", y="Time (ms)", color="Operation", barmode="group",
                                              log_y=True, labels={"Algorithm": ""},
                                              title=f"{kind}: time in ms (log scale)")), width="stretch")
                b.plotly_chart(decades(px.bar(z, x="Algorithm", y="Bytes", color="Item", barmode="group",
                                              log_y=True, labels={"Algorithm": ""},
                                              title=f"{kind}: sizes in bytes (log scale)")), width="stretch")
            st.dataframe(algos, width="stretch", hide_index=True)
            st.download_button("Download measurements (CSV)", algos.to_csv(index=False), "benchmarks.csv")
    else:
        html('<p class="q-note">Speed has not been measured yet. Timings depend on the machine, so they are '
             'taken live when you press the button.</p>')

# ------------------------------------------------------------------ summary
else:
    html(ui.step_header(0, 6, "Summary", "The whole analysis of this project in one place."))
    st.subheader(title)
    band()
    done = ensure_plan(analysis) if todo else None
    best = pipeline.best_result(done) if done else None
    html(ui.meaning(explain.scan_meaning(analysis), "What was found"))
    if analysis.components:
        html(ui.meaning(explain.risk_meaning(analysis.components), "Where the risk is"))
    if recs:
        html(ui.meaning(explain.replace_meaning(recs), "What to replace it with"))
    plan_rows = None
    if best:
        html(ui.meaning(explain.plan_meaning(done.model, best), "The migration plan"))
        html(ui.phase_lanes(done.model, best.assignment, level))
        html(ui.meaning(explain.solver_meaning(done.results), "How the solvers compared"))
        plan_rows = pd.DataFrame(pipeline.plan_table(done.model, best))
    report = explain.build_report(title, analysis, done if best else None, best, {
        "Migration plan": plan_rows,
        "Solvers": solver_table(done) if best else None,
        "Modules": comp_table,
        "Replacements": rec_table,
        "Crypto inventory": findings.drop(columns=["family", "vulnerable"], errors="ignore"),
    })
    a, b, _ = st.columns([2, 2, 3])
    a.download_button("Download full report (HTML)", report, "migration_report.html", "text/html",
                      type="primary", width="stretch")
    b.button("Analyse another project", on_click=go_to, args=(0,), width="stretch")

nav_buttons(step)
