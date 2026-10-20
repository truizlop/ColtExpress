"""Plot the completed, selected-on development evidence without reading holdouts."""

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/v3"
analysis_path = EXP / "development-analysis.json"
selection_path = EXP / "selection.json"
analysis = json.loads(analysis_path.read_text())
selection = json.loads(selection_path.read_text())
comparisons = analysis["comparisons"]
assert {r["candidate"] for r in comparisons} == set(selection["considered"])
assert (
    next(r for r in comparisons if r["candidate"] == selection["candidate"])
    == selection["development"]
)
rows = [r for r in comparisons if r["candidate"] != "release"]

plt.rcParams.update(
    {"font.family": "DejaVu Sans", "font.size": 10, "svg.fonttype": "none"}
)
fig, ax = plt.subplots(figsize=(12.5, 7.8), facecolor="#faf9f6")
ax.set_facecolor("#faf9f6")
labels = []
for i, row in enumerate(rows):
    name, step = row["candidate"].rsplit("-", 1)
    label = {
        "control": "Control",
        "champion": "Champion league",
        "hard": "Planning opponents",
    }[name] + f" · {step}"
    selected = row["candidate"] == selection["candidate"]
    allowed = row["mode_guardrails_passed"]
    if selected:
        label += "  — selected"
    if not allowed:
        label += "  ×"
    labels.append(label)
    result = row["primary_standard_expert"]["paired_difference"]
    mean = result["mean"] * 100
    low, high = [x * 100 for x in result["ci95"]]
    color = "#b75226" if selected else "#626b73"
    ax.errorbar(
        mean,
        i,
        xerr=[[mean - low], [high - mean]],
        fmt="o" if allowed else "x",
        color=color,
        ecolor=color,
        markersize=7 if selected else 5,
        capsize=3,
        linewidth=2 if selected else 1.2,
        zorder=3,
    )
    ax.text(
        1.025,
        i,
        f"{mean:+.2f}  [{low:+.2f}, {high:+.2f}]",
        transform=ax.get_yaxis_transform(),
        va="center",
        color=color,
        fontweight="bold" if selected else "normal",
        fontsize=10,
    )

ax.set_yticks(range(len(rows)), labels)
ax.invert_yaxis()
ax.set_xlim(-12.5, 13)
ax.set_xticks([-10, -5, 0, 5, 10])
ax.axvline(0, color="#232a30", linewidth=1.1, zorder=2)
ax.grid(axis="x", color="#dadbd9", linewidth=0.65, zorder=0)
ax.tick_params(axis="both", length=0, pad=8)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_xlabel(
    "Change in standard/expert winning credit (percentage points)", labelpad=14
)
fig.suptitle(
    "Development comparison against the released model",
    x=0.045,
    y=0.965,
    ha="left",
    fontsize=18,
    fontweight="bold",
    color="#20272c",
)
fig.text(
    0.045,
    0.918,
    "120 standard + 120 expert games per checkpoint · paired 95% intervals",
    color="#50585e",
    fontsize=11,
)
fig.text(
    0.045,
    0.875,
    "Orange: selected for holdout     ×: failed a mode regression limit",
    color="#50585e",
    fontsize=10,
)
fig.text(0.765, 0.875, "Gain [95% interval]", color="#50585e", fontsize=10)
fig.text(
    0.045,
    0.062,
    "Primary score weights standard and expert equally. Team outcomes are a separate selection guardrail.",
    color="#50585e",
    fontsize=10,
)
fig.text(
    0.045,
    0.035,
    "These results were used for selection; they do not establish independent improvement.",
    color="#50585e",
    fontsize=10,
)
fig.subplots_adjust(left=0.265, right=0.735, top=0.84, bottom=0.16)
outputs = []
for extension in ["png", "svg"]:
    output = EXP / f"development-comparison.{extension}"
    fig.savefig(
        output, dpi=160, metadata={"Date": None} if extension == "svg" else None
    )
    outputs.append(str(output.relative_to(ROOT)))
plt.close(fig)
provenance = {
    "scope": "Development evidence only. This plot does not read holdout results.",
    "inputs": {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [analysis_path, selection_path]
    },
    "generator": str(Path(__file__).relative_to(ROOT)),
    "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "matplotlib": matplotlib.__version__,
    "outputs": outputs,
}
(EXP / "development-plot-provenance.json").write_text(
    json.dumps(provenance, indent=2) + "\n"
)
print(json.dumps(provenance, indent=2))
