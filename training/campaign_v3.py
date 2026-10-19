"""Reserved-seed, frozen-opponent evaluation for the October continuation campaign."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/v3"
BASELINE = "experiments/v3/models/express128-release.json"
BASELINE_SHA = "06cda0d0fd8fa86a3b856e1ee8166368f2031b8738fd050a1005662aa5d3fb00"


def source_hash():
    digest = hashlib.sha256()
    for name in ["training/arena.ts"] + [
        str(p.relative_to(ROOT))
        for d in ["src/game", "src/ai"]
        for p in sorted((ROOT / d).glob("*.ts"))
    ]:
        digest.update(name.encode())
        digest.update((ROOT / name).read_bytes())
    return digest.hexdigest()


def initialize():
    path = EXP / "plan.json"
    if path.exists():
        return json.loads(path.read_text())
    training_seeds = set()
    configs = []
    for cfg in (ROOT / "training/runs").glob("*/config.json"):
        c = json.loads(cfg.read_text())
        if all(k in c for k in ["seed", "iterations", "batch"]):
            configs.append(str(cfg.relative_to(ROOT)))
            training_seeds.update(
                (c["seed"] + i * 1000003 + j * 7919) & 0xFFFFFFFF
                for i in range(c["iterations"])
                for j in range(c["batch"])
            )
    for c in json.loads((ROOT / "experiments/training-summary.json").read_text()):
        batch = c["games"] // c["iterations"]
        training_seeds.update(
            (c["seed"] + i * 1000003 + j * 7919) & 0xFFFFFFFF
            for i in range(c["iterations"])
            for j in range(batch)
        )
    for manifest in (ROOT / "training/runs").glob("*/manifest.json"):
        c = json.loads(manifest.read_text())
        progress = manifest.parent / "complete.json"
        if not progress.exists():
            progress = manifest.parent / "progress.json"
        if "targetPositions" in c and "seed" in c and progress.exists():
            count = json.loads(progress.read_text())["games"] + 1
            training_seeds.update(
                (c["seed"] + i * 31337) & 0xFFFFFFFF for i in range(count)
            )
    old = json.loads((ROOT / "experiments/v2/plan.json").read_text())
    used = set(training_seeds)
    for phase in ["development", "selection", "final_holdout"]:
        used.update(
            (base + i * 31337) & 0xFFFFFFFF
            for base in old[f"{phase}_seeds"]
            for i in range(2000)
        )
    suites = {}
    base = 3900000011
    for phase, counts in [
        ("screen", [240, 240, 120]),
        ("development", [120, 120, 40]),
        ("holdout", [480, 240, 120]),
    ]:
        suites[phase] = {}
        for name, games in zip(["standard", "expert", "team"], counts):
            while used.intersection(
                (base + i * 31337) & 0xFFFFFFFF for i in range(games)
            ):
                base += 137
            seeds = {(base + i * 31337) & 0xFFFFFFFF for i in range(games)}
            assert len(seeds) == games
            used.update(seeds)
            suites[phase][name] = {
                "seed": base,
                "games": games,
                "players": [2] if name == "team" else [3, 4, 5, 6],
                "expert": name == "expert",
            }
            base += 20000000
    plan = {
        "purpose": "Continue training the frozen Express128 champion and require independent evidence before promotion",
        "baseline": BASELINE,
        "baseline_sha256": BASELINE_SHA,
        "arena_source_sha256": source_hash(),
        "training": {
            "control": {
                "run": "training/runs/v3-control",
                "restored_iteration": 256,
                "initial_stop": 512,
                "maximum_iteration": 1024,
                "batch": 96,
            },
            "champion_league": {
                "run": "training/runs/v3-champion-league",
                "initial_stop": 256,
                "maximum_iteration": 512,
                "batch": 96,
            },
        },
        "suites": suites,
        "screen": "Fast Bandit policy versus fixed learned and scripted opponents. Diagnostic only; cannot justify a release.",
        "development": "Actual browser Legend against the frozen current Legend in every other seat. Select on the equal-weight average of standard and expert; team is a separate guardrail.",
        "holdout": "Evaluate one selected frozen candidate and the released champion on matching fresh setups using the actual browser Legend function. Do not tune to these outcomes.",
        "promotion_rule": "Paired 95% stratified bootstrap interval for the equal-weight standard/expert winning-credit gain must exclude zero; no individual mode may decline by more than 5 percentage points, including teams. Otherwise retain the release.",
        "seed_audit": {
            "planned_training_seeds": len(training_seeds),
            "training_configs": configs,
            "disjoint_from_training_and_v2_reserved_seeds": True,
        },
        "human_strength_claim": False,
    }
    path.write_text(json.dumps(plan, indent=2) + "\n")
    return plan


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--initialize", action="store_true")
    p.add_argument("--candidate", default="release")
    p.add_argument("--model", default=BASELINE)
    p.add_argument(
        "--phase", choices=["screen", "development", "holdout"], default="screen"
    )
    p.add_argument(
        "--suites",
        nargs="+",
        choices=["standard", "expert", "team"],
        default=["standard", "expert", "team"],
    )
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--chunks", type=int, default=16)
    args = p.parse_args()
    plan = initialize()
    assert (
        hashlib.sha256((ROOT / BASELINE).read_bytes()).hexdigest()
        == plan["baseline_sha256"]
        == BASELINE_SHA
    )
    assert source_hash() == plan["arena_source_sha256"], (
        "Arena or AI source changed after seeds were reserved"
    )
    if args.initialize:
        print(
            json.dumps(
                {"plan": str(EXP / "plan.json"), "seed_audit": plan["seed_audit"]},
                indent=2,
            )
        )
        return
    if args.phase == "holdout":
        selected = json.loads((EXP / "selection.json").read_text())
        if args.candidate != "release":
            assert args.candidate == selected["candidate"]
            assert args.model == selected["model"]
            assert (
                hashlib.sha256((ROOT / args.model).read_bytes()).hexdigest()
                == selected["sha256"]
            )
        else:
            assert args.model == BASELINE
        assert selected["source_sha256"] == source_hash()
        for name, expected in selected["tool_hashes"].items():
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, (
                f"Frozen evaluation tool changed: {name}"
            )
    profile = "bandit" if args.phase == "screen" else "legend"
    opponents = [{"name": "release-legend", "model": BASELINE, "difficulty": "legend"}]
    if args.phase == "screen":
        opponents = [
            {"name": "release-bandit", "model": BASELINE, "difficulty": "bandit"},
            {"name": "release-greedy", "model": BASELINE, "temperature": 0.08},
            {
                "name": "old-release",
                "model": "experiments/v2/models/express64-release.json",
                "temperature": 0.08,
            },
            {"name": "strategist", "baseline": "strategist"},
        ]
    out = EXP / args.phase
    out.mkdir(exist_ok=True)
    for suite in args.suites:
        name = f"{args.candidate}-{suite}"
        path = out / f"{name}-config.json"
        config = {
            "name": name,
            "candidate": {
                "name": args.candidate,
                "model": args.model,
                "difficulty": profile,
            },
            "opponents": opponents,
            **plan["suites"][args.phase][suite],
            "lineup": "rotating",
            "output": str((out / f"{name}.json").relative_to(ROOT)),
        }
        if path.exists():
            assert json.loads(path.read_text()) == config, (
                "Cannot overwrite a different experiment"
            )
        else:
            path.write_text(json.dumps(config, indent=2) + "\n")
        subprocess.run(
            [
                sys.executable,
                "training/arena_parallel.py",
                str(path),
                "--output-dir",
                f"training/runs/v3-arenas/{args.phase}/{name}",
                "--jobs",
                str(args.jobs),
                "--chunks",
                str(args.chunks),
            ],
            cwd=ROOT,
            check=True,
        )
        report = json.loads((ROOT / config["output"]).read_text())
        assert report["provenance"]["sourceSha256"] == plan["arena_source_sha256"]
        for model, digest in report["provenance"]["models"].items():
            assert hashlib.sha256((ROOT / model).read_bytes()).hexdigest() == digest


if __name__ == "__main__":
    main()
