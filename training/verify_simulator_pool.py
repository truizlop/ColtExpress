"""Verify legacy passthrough, multi-process routing, seed accounting and exact restore."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch
from train import Bridge
from train_v2 import SimulatorPool

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "training/runs/v3-simulator-check"
OUT.mkdir(parents=True, exist_ok=True)
rr = np.random.default_rng(180331)
anchor = "experiments/v3/models/express128-release.json"
checks = []
for workers in [1, 3]:
    left = (
        Bridge("node", "training/bridge.mjs")
        if workers == 1
        else SimulatorPool("node", "training/bridge.mjs", workers)
    )
    right = SimulatorPool("node", "training/bridge.mjs", workers)
    games = 0
    try:
        for msg in [
            {
                "cmd": "pool",
                "paths": [anchor, "experiments/v2/models/express64-release.json"],
                "anchorCount": 1,
            },
            {"cmd": "planner", "path": anchor},
        ]:
            assert left.send(msg) == right.send(msg)
        for seed in [187337, 918779]:
            start = {
                "cmd": "start",
                "batch": 10,
                "seed": seed,
                "mode": "ppo",
                "league": "stable",
                "featureVersion": 2,
                "learnerFraction": 0.35,
                "strategistFraction": 0.15,
                "plannerFraction": 0.05,
                "expertFraction": 0.5,
                "anchorFraction": 0.5,
                "reportSetups": True,
            }
            a, b = left.send(start), right.send(start)
            terminals = []
            while True:
                assert a == b, "Non-deterministic simulator results"
                assert len({r["env"] for r in a["rows"]}) == len(a["rows"])
                assert all(0 <= r["env"] < 10 for r in a["rows"])
                terminals.extend(a["completed"])
                if not a["rows"]:
                    break
                step = {
                    "cmd": "step",
                    "choices": [
                        [r["env"], int(rr.integers(len(r["actions"])))]
                        for r in a["rows"]
                    ],
                }
                a, b = left.send(step), right.send(step)
            assert len(terminals) == len({r["episode"] for r in terminals}) == 10
            assert {r["seed"] for r in terminals} == {
                (seed + i * 7919) & 0xFFFFFFFF for i in range(10)
            }
            games += len(terminals)
    finally:
        left.close()
        right.close()
    checks.append(
        {
            "simulators": workers,
            "games": games,
            "same_records": True,
            "unique_episode_ids": True,
            "prescribed_game_seeds": True,
        }
    )
common = [
    sys.executable,
    "training/train_v2.py",
    "--iterations",
    "3",
    "--batch",
    "8",
    "--players",
    "3",
    "--threads",
    "1",
    "--simulators",
    "2",
    "--seed",
    "287133",
    "--save-every",
    "1",
    "--expert-fraction",
    ".5",
    "--anchor-fraction",
    ".5",
    "--learner-fraction",
    ".25",
    "--planner-fraction",
    ".25",
    "--planner-model",
    anchor,
    "--behavior-temperature",
    ".3",
    "--anchor",
    anchor,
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
torch.set_num_threads(1)
a = torch.load(OUT / "whole/ppo-00003.pt", map_location="cpu", weights_only=True)
b = torch.load(OUT / "split/ppo-00003.pt", map_location="cpu", weights_only=True)
error = max(
    float((a["state_dict"][k] - b["state_dict"][k]).abs().max())
    for k in a["state_dict"]
)
assert error == 0 and a["steps"] == b["steps"] and a["games"] == b["games"]
report = {
    "trajectory_checks": checks,
    "resume_simulators": 2,
    "resume_maximum_weight_difference": error,
    "resume_decisions_match": a["steps"] == b["steps"],
    "resume_games_match": a["games"] == b["games"],
    "passed": True,
}
(ROOT / "experiments/v3/simulator-pool-verification.json").write_text(
    json.dumps(report, indent=2) + "\n"
)
print(json.dumps(report, indent=2))
