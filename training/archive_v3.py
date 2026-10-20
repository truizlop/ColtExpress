"""Archive completed continuation work without double-counting the restored parent."""

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments/v3"
PARENT = {"games": 24576, "decisions": 1647150, "iteration": 256, "seconds": 2947.87}
branches = []
plan = json.loads((OUT / "plan.json").read_text())
runs = {
    "v3-control": plan["training"]["control"]["initial_stop"],
    "v3-champion-league": plan["training"]["champion_league"]["initial_stop"],
}
extension = OUT / "planning-opponent-extension.json"
if extension.exists():
    extra = json.loads(extension.read_text())
    runs[Path(extra["run"]).name] = extra["initial_stop"]
continuation = OUT / "champion-continuation.json"
if continuation.exists():
    extra = json.loads(continuation.read_text())
    runs[Path(extra["run"]).name] = extra["final_stop"]
for run, minimum_iteration in runs.items():
    source = ROOT / "training/runs" / run
    config = json.loads((source / "config.json").read_text())
    history = json.loads((source / "metrics.json").read_text())
    last = history[-1]
    assert last["iteration"] == (config.get("stop_after") or config["iterations"]), (
        f"{run} is not at its configured stopping point"
    )
    assert last["iteration"] >= minimum_iteration, (
        f"{run} has not completed its planned initial budget"
    )
    assert json.loads((source / "parity.json").read_text())["passed"]
    initial = PARENT if run == "v3-control" else dict.fromkeys(PARENT, 0)
    fresh = [row for row in history if row["iteration"] > initial["iteration"]]
    destination = OUT / "training" / run
    destination.mkdir(parents=True, exist_ok=True)
    for name in ["config.json", "provenance.json", "parity.json"]:
        shutil.copyfile(source / name, destination / name)
    if (source / "smoke-config.json").exists():
        for name in ["smoke-config.json", "smoke-parity.json"]:
            shutil.copyfile(source / name, destination / name)
    if (source / "iteration-256-config.json").exists():
        for name in ["iteration-256-config.json", "iteration-256-parity.json"]:
            shutil.copyfile(source / name, destination / name)
    (destination / "metrics.json").write_text(json.dumps(fresh, indent=2) + "\n")
    checkpoint = source / f"ppo-{last['iteration']:05}.json"
    record = {
        "run": run,
        "initial_iteration": initial["iteration"],
        "completed_iteration": last["iteration"],
        "additional_games": last["cumulative_games"] - initial["games"],
        "additional_learner_decisions": last["decisions"] - initial["decisions"],
        "training_seconds": last["seconds"] - initial["seconds"],
        "games_with_planning_opponent": sum(
            row["games_with_planning_opponent"] for row in fresh
        ),
        "latest_checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        "config": config,
    }
    if all("games_by_setup" in row for row in fresh):
        record["games_by_setup"] = {
            key: sum(row["games_by_setup"][key] for row in fresh)
            for key in fresh[0]["games_by_setup"]
        }
        assert sum(record["games_by_setup"].values()) == record["additional_games"]
    branches.append(record)
summary = {
    "scope": "Additional training in the October 19 continuation campaign only. Excludes reused parent experience, verification runs and evaluation games. All counts are completed work.",
    "additional_games": sum(r["additional_games"] for r in branches),
    "additional_learner_decisions": sum(
        r["additional_learner_decisions"] for r in branches
    ),
    "branches": branches,
}
selection_path = OUT / "selection.json"
if selection_path.exists():
    selection = json.loads(selection_path.read_text())
    model = json.loads((ROOT / selection["model"]).read_text())
    control = "v3-control" in selection["original_model"]
    summary["selected_checkpoint_additional_lineage"] = {
        "games": model["metadata"]["games"] - (PARENT["games"] if control else 0),
        "learner_decisions": model["steps"] - (PARENT["decisions"] if control else 0),
        "note": "Selected for final evaluation; this does not itself mean it passed promotion.",
    }
(OUT / "training-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
