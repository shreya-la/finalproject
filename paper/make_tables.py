"""Turns the experiment CSV files into the LaTeX tables and numbers used by paper.tex.

Run from the project folder after experiments/run_experiments.py:
    python paper/make_tables.py
"""

import shutil
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "experiments" / "results"
OUT = HERE / "generated"
OUT.mkdir(exist_ok=True)

for name in ("e2_p_optimal", "e2_approximation_ratio", "e3_classical_energy"):
    shutil.copy(RESULTS / f"{name}.png", HERE / "figures" / f"{name}.png")

# ---- QAOA table -----------------------------------------------------------
mean = pd.read_csv(RESULTS / "e2_qaoa_summary.csv")
std = pd.read_csv(RESULTS / "e2_qaoa_std.csv")
raw = pd.read_csv(RESULTS / "e2_qaoa_raw.csv")
rows = []
for (_, m), (_, s) in zip(mean.iterrows(), std.iterrows()):
    rows.append(
        f"{int(m['Qubits'])} & {int(m['Layers p'])} & {m['Approximation ratio']:.3f} $\\pm$ {s['Approximation ratio']:.3f} & "
        f"{100 * m['P(valid)']:.1f} & {100 * m['P(optimal)']:.2f} & {m['Amplification']:.0f} & "
        f"{100 * m['QAOA success (2048 shots)']:.0f} & {100 * m['Uniform success (2048 shots)']:.0f} & "
        f"{m['Time (s)']:.1f} \\\\")
    if int(m["Layers p"]) == 3 and int(m["Qubits"]) != int(mean["Qubits"].max()):
        rows.append("\\hline")
HEAD = ("\\begin{tabular}{@{}rrcrrrrrr@{}}\n\\toprule\n"
        "Qubits & $p$ & Approx.\\ ratio & P(valid) \\% & P(optimal) \\% & Amplification & "
        "QAOA success \\% & Uniform success \\% & Time (s)\\\\\n\\midrule\n")
(OUT / "qaoa_table.tex").write_text(HEAD + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}%\n")

big = mean[mean["Qubits"] == mean["Qubits"].max()].set_index("Layers p")
small = mean[mean["Qubits"] == mean["Qubits"].min()].set_index("Layers p")
numbers = {
    "qaoaInstances": f"{raw['Seed'].nunique()}",
    "qaoaRuns": f"{len(raw)}",
    "qaoaMaxQubits": f"{int(mean['Qubits'].max())}",
    "qaoaRatioMin": f"{mean['Approximation ratio'].min():.3f}",
    "qaoaRatioMax": f"{mean['Approximation ratio'].max():.3f}",
    "qaoaPoptSmall": f"{100 * small.loc[3, 'P(optimal)']:.1f}",
    "qaoaPoptBig": f"{100 * big.loc[3, 'P(optimal)']:.2f}",
    "qaoaPoptBigOne": f"{100 * big.loc[1, 'P(optimal)']:.3f}",
    "qaoaPvalidBig": f"{100 * big.loc[3, 'P(valid)']:.1f}",
    "qaoaAmpBig": f"{big.loc[3, 'Amplification']:.0f}",
    "qaoaAmpSmall": f"{small.loc[3, 'Amplification']:.1f}",
    "qaoaSuccessBig": f"{100 * big.loc[3, 'QAOA success (2048 shots)']:.0f}",
    "uniformSuccessBig": f"{100 * big.loc[3, 'Uniform success (2048 shots)']:.1f}",
    "qaoaFoundAll": f"{100 * raw['Found optimum'].mean():.0f}",
    "qaoaFoundBig": f"{100 * raw[raw['Qubits'] == raw['Qubits'].max()]['Found optimum'].mean():.0f}",
    "qaoaTimeBig": f"{big.loc[3, 'Time (s)']:.0f}",
    "qaoaFoundDeep": f"{100 * raw[raw['Layers p'] == 3]['Found optimum'].mean():.0f}",
    "qaoaFoundBigDeep": f"{100 * raw[(raw['Qubits'] == raw['Qubits'].max()) & (raw['Layers p'] == 3)]['Found optimum'].mean():.0f}",
    "qaoaFoundBigOne": f"{100 * raw[(raw['Qubits'] == raw['Qubits'].max()) & (raw['Layers p'] == 1)]['Found optimum'].mean():.0f}",
}
(OUT / "numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))
print((OUT / "qaoa_table.tex").read_text())
print((OUT / "numbers.tex").read_text())
