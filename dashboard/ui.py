"""Look and feel of the dashboard: colours, stylesheet, and small HTML building blocks.

Everything that comes from a scanned project (file names, code) is escaped
before it is placed into HTML.
"""

import re
from html import escape

import plotly.graph_objects as go
import plotly.io as pio

INK = "#1B2340"
MUTED = "#5C6585"
PAPER = "#F6F7FB"
SURFACE = "#FFFFFF"
LINE = "#DCE0EC"
VIOLET = "#4B3FD6"
TEAL = "#0E9F8A"
AMBER = "#D99A06"
ORANGE = "#E0702B"
RED = "#D6334A"

THREAT_LABEL = {"shor": "Broken by Shor's algorithm", "classical": "Weak against classical attacks",
                "grover": "Weakened by Grover's algorithm", "safe": "Quantum-safe"}
THREAT_COLOUR = {"shor": RED, "classical": ORANGE, "grover": AMBER, "safe": TEAL}
LEVEL_COLOUR = {"Critical": RED, "High": ORANGE, "Medium": AMBER, "Low": "#7B86A8", "Safe": TEAL}
SERIES = [VIOLET, TEAL, ORANGE, "#2F86D6", "#A0468C", AMBER]

FONT = "'IBM Plex Sans', 'Segoe UI', system-ui, sans-serif"
MONO = "'IBM Plex Mono', Consolas, monospace"

pio.templates["qsmf"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, color=INK, size=13),
    title=dict(font=dict(size=15, color=INK), x=0, xanchor="left"),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=SERIES,
    xaxis=dict(gridcolor=LINE, linecolor=LINE, zerolinecolor=LINE),
    yaxis=dict(gridcolor=LINE, linecolor=LINE, zerolinecolor=LINE),
    margin=dict(l=10, r=10, t=48, b=10),
    legend=dict(orientation="h", y=-0.22, x=0, title_text=""),
))
pio.templates.default = "qsmf"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap');

html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp button, .stApp input, .stApp textarea, .stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"], .stApp [data-baseweb="tab"], .stApp [data-baseweb="select"],
.stApp [data-testid="stMetricValue"], .stApp [data-testid="stMetricLabel"] {{ font-family: {FONT} !important; }}
[data-testid="stHeader"] {{ background: transparent; height: 0; }}
.stApp {{ background: {PAPER}; }}
.block-container {{ padding-top: 2.6rem; max-width: 1240px; }}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none; }}
h1, h2, h3 {{ letter-spacing: -0.01em; color: {INK}; }}
h2 {{ font-size: 1.35rem; font-weight: 600; margin-top: .4rem; }}
h3 {{ font-size: 1.05rem; font-weight: 600; }}

.stApp p.q-title {{ font-size: 2rem; font-weight: 600; line-height: 1.2; letter-spacing: -0.02em; color: {INK}; margin: 0; }}
.stApp p.q-lede {{ color: {MUTED}; font-size: 1.02rem; max-width: 62ch; margin: .35rem 0 1.1rem; }}
.stApp p.q-note {{ color: {MUTED}; font-size: .92rem; max-width: 75ch; }}
.q-mono {{ font-family: {MONO}; font-size: .84em; }}

/* summary band: the project's state in one row */
.q-band {{ display: grid; grid-template-columns: minmax(400px, 1.1fr) 1.6fr; gap: 34px; align-items: center;
          background: {SURFACE}; border: 1px solid {LINE}; border-radius: 14px; padding: 22px 26px; margin: 6px 0 4px; }}
.q-score {{ display: flex; align-items: baseline; gap: 10px; }}
.q-score b {{ font-size: 3.4rem; font-weight: 600; line-height: 1; letter-spacing: -0.03em; }}
.q-score span {{ color: {MUTED}; }}
.q-verdict {{ margin-top: 6px; font-weight: 500; }}
.q-facts {{ display: grid; grid-template-columns: repeat(4, auto); gap: 4px 22px; justify-content: start; margin-top: 16px; color: {MUTED}; font-size: .86rem; }}
.q-facts span {{ display: flex; flex-direction: column; }}
.q-facts b {{ color: {INK}; font-weight: 600; font-size: 1.25rem; }}

/* crypto spectrum: one tick per cryptographic usage */
.q-spectrum {{ display: flex; gap: 2px; height: 46px; align-items: stretch; }}
.q-spectrum i {{ flex: 1 1 0; min-width: 2px; border-radius: 2px; }}
.q-spectrum-empty {{ height: 46px; border: 1px dashed {LINE}; border-radius: 6px; display: grid; place-items: center;
                    color: {MUTED}; font-size: .9rem; }}
.q-legend {{ display: flex; gap: 18px; flex-wrap: wrap; margin-top: 10px; font-size: .85rem; color: {MUTED}; }}
.q-legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; }}
.q-caption {{ font-size: .85rem; color: {MUTED}; margin-bottom: 8px; }}

/* replacement list */
.q-file {{ font-family: {MONO}; font-size: .9rem; font-weight: 500; margin: 20px 0 6px; color: {INK}; }}
.q-swap {{ display: grid; grid-template-columns: 46px 170px 22px 1fr; gap: 10px; align-items: baseline;
          padding: 9px 0; border-top: 1px solid {LINE}; }}
.q-swap .ln {{ font-family: {MONO}; font-size: .8rem; color: {MUTED}; }}
.q-swap .old {{ color: {RED}; font-weight: 500; text-decoration: line-through; text-decoration-color: rgba(214,51,74,.45); }}
.q-swap .old.mild {{ color: {ORANGE}; text-decoration-color: rgba(224,112,43,.45); }}
.q-swap .to {{ color: {MUTED}; }}
.q-swap .new {{ color: {TEAL}; font-weight: 600; }}
.q-swap .std {{ color: {MUTED}; font-size: .82rem; margin-left: 8px; }}
.q-swap .why {{ color: {MUTED}; font-size: .86rem; margin-top: 2px; max-width: 78ch; }}

/* phase lanes */
.q-lanes {{ display: grid; gap: 14px; margin: 8px 0 18px; }}
.q-lane {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; padding: 14px 14px 8px; }}
.q-lane h4 {{ margin: 0; font-size: 1rem; font-weight: 600; color: {INK}; }}
.q-lane .load {{ color: {MUTED}; font-size: .85rem; margin-bottom: 10px; }}
.q-item {{ border-left: 4px solid {LINE}; background: {PAPER}; border-radius: 4px 8px 8px 4px; padding: 8px 10px; margin-bottom: 8px; }}
.q-item .name {{ font-family: {MONO}; font-size: .86rem; font-weight: 500; color: {INK}; word-break: break-all; }}
.q-item .meta {{ color: {MUTED}; font-size: .82rem; }}
.q-empty {{ color: {MUTED}; font-size: .85rem; padding: 6px 0 10px; }}

[data-testid="stSidebar"] {{ border-right: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 500; padding: 10px 16px; }}
.stTabs [data-baseweb="tab"] p {{ font-size: 1rem; }}
.stButton > button, .stDownloadButton > button {{ border-radius: 9px; font-weight: 500; }}
:focus-visible {{ outline: 2px solid {VIOLET}; outline-offset: 2px; }}
@media (max-width: 800px) {{
  .q-band {{ grid-template-columns: 1fr; }}
  .q-facts {{ grid-template-columns: repeat(2, auto); }}
  .q-swap {{ grid-template-columns: 40px 1fr; }}
  .q-swap .to {{ display: none; }}
  .q-lanes {{ grid-template-columns: 1fr !important; }}
}}
/* guided flow */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] {{ display: none; }}
.q-brand {{ font-size: 1.15rem; font-weight: 600; color: {INK}; letter-spacing: -0.01em; margin: 0; }}
.q-brand span {{ color: {MUTED}; font-weight: 400; margin-left: 10px; font-size: .92rem; }}
.q-strip {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding: 10px 0 2px; color: {MUTED}; font-size: .92rem; }}
.q-strip b {{ color: {INK}; font-weight: 600; }}
.q-pill {{ color: #fff; font-weight: 600; font-size: .82rem; padding: 3px 10px; border-radius: 999px; }}
.q-stepno {{ color: {MUTED}; font-size: .9rem; margin: 18px 0 0; }}
.stApp p.q-steptitle {{ font-size: 1.75rem; font-weight: 600; letter-spacing: -0.02em; line-height: 1.2; color: {INK}; margin: 2px 0 8px; }}
.stApp p.q-what {{ font-size: 1.03rem; color: {INK}; max-width: 70ch; margin: 0 0 18px; }}
.q-means {{ background: {SURFACE}; border: 1px solid {LINE}; border-left: 4px solid {VIOLET}; border-radius: 4px 12px 12px 4px;
           padding: 16px 22px 12px; margin: 18px 0 14px; }}
.q-means h4 {{ margin: 0 0 6px; padding: 0; font-size: 1rem; font-weight: 600; color: {INK}; }}
.q-means ul {{ margin: 0; padding-left: 1.1rem; }}
.q-means li {{ color: {INK}; font-size: .96rem; line-height: 1.55; margin: 5px 0; max-width: 82ch; }}
.q-means code, .q-what code {{ font-family: {MONO}; font-size: .86em; background: {PAPER}; color: {INK}; padding: 1px 5px; border-radius: 4px; }}
.q-term {{ border-bottom: 1px dotted {MUTED}; cursor: help; }}

/* start page */
.stApp p.q-hero {{ font-size: 2.5rem; font-weight: 600; letter-spacing: -0.03em; line-height: 1.12; color: {INK}; margin: 22px 0 10px; max-width: 20ch; }}
.q-intro {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 26px 0 30px; }}
.q-intro div {{ padding: 2px 26px; border-left: 1px solid {LINE}; }}
.q-intro div:first-child {{ padding-left: 0; border-left: 0; }}
.q-intro h4 {{ margin: 0 0 6px; padding: 0; font-size: 1rem; font-weight: 600; color: {INK}; }}
.q-intro p {{ margin: 0; color: {MUTED}; font-size: .93rem; line-height: 1.55; }}

/* replacement summary */
.q-sum {{ display: grid; grid-template-columns: minmax(120px, 220px) 22px 1fr auto; gap: 10px 12px; align-items: baseline;
         background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; padding: 16px 22px; }}
.q-sum .old {{ color: {RED}; font-weight: 500; }}
.q-sum .old.mild {{ color: {ORANGE}; }}
.q-sum .to {{ color: {MUTED}; }}
.q-sum .new {{ color: {TEAL}; font-weight: 600; }}
.q-sum .n {{ color: {MUTED}; font-size: .88rem; white-space: nowrap; }}

/* before and after strips */
.q-compare {{ display: grid; grid-template-columns: 70px 1fr 150px; gap: 14px 18px; align-items: center;
             background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; padding: 20px 24px; }}
.q-compare .lab {{ font-weight: 600; color: {INK}; }}
.q-compare .q-spectrum {{ height: 34px; }}
.q-compare .val {{ color: {MUTED}; font-size: .88rem; }}
.q-compare .val b {{ font-size: 1.5rem; font-weight: 600; margin-right: 6px; }}

/* glossary */
[data-testid="stDialog"] p, [data-testid="stDialog"] h2, [data-testid="stDialog"] div {{ font-family: {FONT} !important; }}
.q-gloss dl {{ margin: 0; max-width: 78ch; }}
.q-gloss h4 {{ margin: 18px 0 2px; padding: 0; font-size: .95rem; color: {MUTED}; font-weight: 600; }}
.q-gloss dt {{ font-weight: 600; color: {INK}; margin-top: 12px; }}
.q-gloss dd {{ margin: 2px 0 0; color: {INK}; font-size: .93rem; line-height: 1.5; }}
.q-gloss dd span {{ color: {MUTED}; }}
hr.q-rule {{ border: 0; border-top: 1px solid {LINE}; margin: 26px 0 14px; }}
[data-testid="stExpander"] details {{ border-radius: 10px; border-color: {LINE}; background: {SURFACE}; }}
[data-testid="stExpander"] summary p {{ font-weight: 500; }}
@media (max-width: 800px) {{
  .q-intro {{ grid-template-columns: 1fr; gap: 18px; }}
  .q-intro div {{ border-left: 0; padding: 0; }}
  .q-sum {{ grid-template-columns: 1fr; gap: 2px; }}
  .q-sum .to {{ display: none; }}
  .q-sum .n {{ margin-bottom: 10px; }}
  .q-compare {{ grid-template-columns: 1fr; gap: 6px; }}
  .stApp p.q-hero {{ font-size: 1.9rem; }}
}}
</style>
"""



def verdict(score):
    if score >= 99.5:
        return TEAL, "Quantum-safe: no vulnerable cryptography found"
    if score >= 70:
        return AMBER, "Mostly ready: a few weak spots remain"
    if score >= 40:
        return ORANGE, "At risk: quantum-vulnerable cryptography in use"
    return RED, "High risk: core cryptography is quantum-vulnerable"


def summary_band(score, files, usages, vulnerable, components, findings):
    """Readiness score next to the crypto spectrum (one tick per usage, worst first)."""
    colour, text = verdict(score)
    order = {"shor": 0, "classical": 1, "grover": 2, "safe": 3}
    ticks = sorted((f for f in findings if f.source != "dependency"), key=lambda f: order[f.threat])
    if ticks:
        strip = '<div class="q-spectrum" role="img" aria-label="One tick per cryptographic usage, coloured by threat">' + "".join(
            f'<i style="background:{THREAT_COLOUR[f.threat]}" title="{escape(f.algorithm)} in {escape(f.file)}"></i>'
            for f in ticks) + "</div>"
    else:
        strip = '<div class="q-spectrum-empty">No cryptography found in this project</div>'
    present = [t for t in order if any(f.threat == t for f in ticks)]
    legend = "".join(f'<span><i style="background:{THREAT_COLOUR[t]}"></i>{THREAT_LABEL[t]}</span>' for t in present)
    return f"""
<div class="q-band">
  <div>
    <div class="q-score"><b style="color:{colour}">{score:.0f}</b><span>/ 100 quantum-readiness</span></div>
    <div class="q-verdict" style="color:{colour}">{text}</div>
    <div class="q-facts"><span><b>{files}</b>files scanned</span><span><b>{usages}</b>crypto usages</span>
      <span><b>{vulnerable}</b>vulnerable</span><span><b>{components}</b>modules affected</span></div>
  </div>
  <div>
    <div class="q-caption">Crypto spectrum: each bar is one place this project uses cryptography</div>
    {strip}
    <div class="q-legend">{legend}</div>
  </div>
</div>"""


def replacement_list(recommendations):
    """Current algorithm -> replacement, grouped by file."""
    by_file = {}
    for r in recommendations:
        by_file.setdefault(r.finding.file, []).append(r)
    parts = []
    for file, recs in by_file.items():
        parts.append(f'<div class="q-file">{escape(file)}</div>')
        for r in sorted(recs, key=lambda r: r.finding.line):
            mild = "" if r.finding.threat == "shor" else " mild"
            line = f"L{r.finding.line}" if r.finding.line else "file"
            parts.append(
                f'<div class="q-swap"><span class="ln">{line}</span>'
                f'<span class="old{mild}">{escape(r.finding.algorithm)}</span><span class="to">&rarr;</span>'
                f'<div><span class="new">{escape(r.replacement)}</span><span class="std">{escape(r.standard)}</span>'
                f'<div class="why">{escape(r.reason)}</div></div></div>')
    return "".join(parts)


def phase_lanes(model, assignment, level):
    """One lane per phase, each listing its components with a risk-coloured edge."""
    loads = model.phase_loads(assignment)
    lanes = []
    for p in range(model.phases):
        members = sorted((i for i, a in enumerate(assignment) if a == p), key=lambda i: -model.risks[i])
        items = "".join(
            f'<div class="q-item" style="border-left-color:{LEVEL_COLOUR[level(model.risks[i])]}">'
            f'<div class="name">{escape(model.names[i])}</div>'
            f'<div class="meta">{level(model.risks[i])} risk {model.risks[i]:.0f}, {model.efforts[i]:g} days</div></div>'
            for i in members) or '<div class="q-empty">Nothing scheduled</div>'
        lanes.append(f'<div class="q-lane"><h4>Phase {p + 1}</h4>'
                     f'<div class="load">{len(members)} module{"" if len(members) == 1 else "s"}, '
                     f'{loads[p]:.1f} person-days</div>{items}</div>')
    return (f'<div class="q-lanes" style="grid-template-columns:repeat({model.phases},minmax(0,1fr))">'
            + "".join(lanes) + "</div>")


def rich(text):
    """Escape text, then show `backticked` names as code."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(text))


def step_header(number, total, title, what):
    label = f'<p class="q-stepno">Step {number} of {total}</p>' if number else ""
    return f'{label}<p class="q-steptitle">{escape(title)}</p><p class="q-what">{rich(what)}</p>'


def meaning(lines, heading="What this means"):
    items = "".join(f"<li>{rich(line)}</li>" for line in lines)
    return f'<div class="q-means"><h4>{escape(heading)}</h4><ul>{items}</ul></div>'


def project_strip(title, score):
    colour, _ = verdict(score)
    return (f'<div class="q-strip"><span>Project</span><b>{escape(title)}</b>'
            f'<span class="q-pill" style="background:{colour}">readiness {score:.0f} / 100</span></div>')


def spectrum(findings):
    order = {"shor": 0, "classical": 1, "grover": 2, "safe": 3}
    ticks = sorted((f for f in findings if f.source != "dependency"), key=lambda f: order[f.threat])
    if not ticks:
        return '<div class="q-spectrum-empty">No cryptography found</div>'
    return '<div class="q-spectrum" role="img" aria-label="One bar per cryptographic usage">' + "".join(
        f'<i style="background:{THREAT_COLOUR[f.threat]}" title="{escape(f.algorithm)} in {escape(f.file)}"></i>'
        for f in ticks) + "</div>"


def compare_strips(rows):
    """rows: (label, findings, score, vulnerable count). One spectrum strip per row."""
    cells = []
    for label, findings, score, vulnerable in rows:
        colour, _ = verdict(score)
        cells.append(f'<div class="lab">{escape(label)}</div>{spectrum(findings)}'
                     f'<div class="val"><b style="color:{colour}">{score:.0f}</b>{vulnerable} vulnerable</div>')
    return '<div class="q-compare">' + "".join(cells) + "</div>"


def swap_summary(recommendations):
    """Distinct 'current -> replacement' pairs with how often each occurs."""
    counts, mild = {}, {}
    for r in recommendations:
        key = (r.finding.algorithm, r.replacement)
        counts[key] = counts.get(key, 0) + 1
        mild[key] = r.finding.threat != "shor"
    cells = []
    for (old, new), n in sorted(counts.items(), key=lambda kv: (mild[kv[0]], -kv[1])):
        cells.append(f'<span class="old{" mild" if mild[(old, new)] else ""}">{escape(old)}</span>'
                     f'<span class="to">&rarr;</span><span class="new">{escape(new)}</span>'
                     f'<span class="n">{n} place{"" if n == 1 else "s"}</span>')
    return '<div class="q-sum">' + "".join(cells) + "</div>"


def intro():
    return """
<div class="q-intro">
  <div><h4>The problem</h4><p>RSA and elliptic-curve encryption protect almost all software today. A large quantum
  computer will break both. Data recorded now can be decrypted later, so systems need to move to new
  algorithms before that happens.</p></div>
  <div><h4>What this tool does</h4><p>It reads a Python project, lists every place it uses cryptography, scores
  the risk, recommends the NIST post-quantum replacement for each, and works out the best order to migrate in.</p></div>
  <div><h4>How to use it</h4><p>Choose a project below, then follow the six steps. Each one explains what it is
  doing and what the result means. The Glossary button explains every technical term.</p></div>
</div>"""


def glossary_html(glossary):
    groups = {}
    for term, (group, short, more) in glossary.items():
        groups.setdefault(group, []).append((term, short, more))
    out = ['<div class="q-gloss">']
    for group, terms in groups.items():
        out.append(f"<h4>{escape(group)}</h4><dl>")
        for term, short, more in terms:
            out.append(f"<dt>{escape(term)}</dt><dd>{escape(short)} <span>{escape(more)}</span></dd>")
        out.append("</dl>")
    return "".join(out) + "</div>"
