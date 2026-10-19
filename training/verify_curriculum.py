"""Check curriculum changes preserve legacy trajectories and restored training."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch
from train import Bridge

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "training/runs/v3-curriculum-check"
OUT.mkdir(parents=True, exist_ok=True)
old = Bridge("node", "training/runs/v2-planning-league/bridge-source.mjs")
new = Bridge("node", "training/bridge.mjs")
rr = np.random.default_rng(710931)
legacy_games = 0
try:
    pool = {
        "cmd": "pool",
        "paths": [
            "experiments/v3/models/express128-release.json",
            "experiments/v2/models/express64-release.json",
        ],
    }
    assert old.send(pool) == new.send(pool)
    for seed in [197311, 887313]:
        msg = {
            "cmd": "start",
            "seed": seed,
            "batch": 16,
            "mode": "ppo",
            "league": "stable",
            "featureVersion": 2,
            "learnerFraction": 0.35,
            "strategistFraction": 0.2,
        }
        a, b = old.send(msg), new.send(msg)
        while True:
            assert a == b, (
                "Default curriculum changed legacy observations or trajectories"
            )
            legacy_games += len(a["completed"])
            if not a["rows"]:
                break
            msg = {
                "cmd": "step",
                "choices": [
                    [r["env"], int(rr.integers(len(r["actions"])))] for r in a["rows"]
                ],
            }
            a, b = old.send(msg), new.send(msg)
    new.send({**pool, "anchorCount": 1})
    curriculum_games = 0
    for expert, anchor in [(0, 1), (1, 0)]:
        result = new.send(
            {
                "cmd": "start",
                "seed": 661139,
                "batch": 24,
                "players": 3,
                "mode": "ppo",
                "league": "stable",
                "featureVersion": 2,
                "learnerFraction": 0,
                "strategistFraction": 0,
                "expertFraction": expert,
                "anchorFraction": anchor,
                "reportSetups": True,
            }
        )
        terminals = result["completed"][:]
        while result["rows"]:
            result = new.send(
                {
                    "cmd": "step",
                    "choices": [
                        [r["env"], int(rr.integers(len(r["actions"])))]
                        for r in result["rows"]
                    ],
                }
            )
            terminals.extend(result["completed"])
        assert len(terminals) == 24
        assert all(t["expert"] == bool(expert) for t in terminals)
        past = [p for t in terminals for p in t["policies"] if p.startswith("past:")]
        assert past and all(p.split(":")[1] == str(1 - anchor) for p in past)
        curriculum_games += len(terminals)
finally:
    old.close()
    new.close()
common = [
    sys.executable,
    "training/train_v2.py",
    "--iterations",
    "3",
    "--batch",
    "4",
    "--players",
    "3",
    "--threads",
    "1",
    "--seed",
    "187133",
    "--save-every",
    "1",
    "--expert-fraction",
    ".5",
    "--anchor-fraction",
    ".5",
    "--planner-fraction",
    ".1",
    "--planner-model",
    "experiments/v3/models/express128-release.json",
    "--anchor",
    "experiments/v3/models/express128-release.json",
]
initial = "training/runs/v2-planning-league/ppo-00256.pt"
for i, cmd in enumerate(
    [
        common + ["--resume", initial, "--output", str(OUT / "whole")],
        common
        + ["--resume", initial, "--stop-after", "1", "--output", str(OUT / "split")],
        common
        + [
            "--resume",
            str(OUT / "split/ppo-00001.pt"),
            "--restore",
            "--output",
            str(OUT / "split"),
        ],
    ]
):
    with (OUT / f"part-{i}.log").open("w") as log:
        subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
a = torch.load(OUT / "whole/ppo-00003.pt", map_location="cpu", weights_only=True)
b = torch.load(OUT / "split/ppo-00003.pt", map_location="cpu", weights_only=True)
error = max(
    float((a["state_dict"][k] - b["state_dict"][k]).abs().max())
    for k in a["state_dict"]
)
assert error == 0 and a["steps"] == b["steps"] and a["games"] == b["games"]
report = {
    "legacy_trajectory_games": legacy_games,
    "curriculum_extreme_games": curriculum_games,
    "resume_weight_difference": error,
    "resume_decisions_match": a["steps"] == b["steps"],
    "passed": True,
}
Path("experiments/v3/curriculum-verification.json").write_text(
    json.dumps(report, indent=2) + "\n"
)
print(json.dumps(report, indent=2))
