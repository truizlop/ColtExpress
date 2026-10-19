"""Evaluate saved milestones using CPU capacity released by earlier jobs."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "training/runs"
RESULTS = ROOT / "experiments/v3/development"


def complete(name):
    return all(
        (RESULTS / f"{name}-{s}.json").exists() for s in ["standard", "expert", "team"]
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cores", type=int, default=8)
    p.add_argument("--hours", type=float, default=8)
    args = p.parse_args()
    assert args.cores >= 2 and args.hours > 0
    (RUNS / "v3-development-queue.pid").write_text(str(os.getpid()) + "\n")
    pending = [
        ("champion-64", "v3-champion-league", 64),
        ("control-384", "v3-control", 384),
        ("champion-128", "v3-champion-league", 128),
        ("control-512", "v3-control", 512),
        ("champion-256", "v3-champion-league", 256),
    ]
    deadline = time.monotonic() + args.hours * 3600
    while not complete("release"):
        if time.monotonic() > deadline:
            raise TimeoutError("Reference tournament did not finish")
        time.sleep(15)
    while pending:
        if time.monotonic() > deadline:
            raise TimeoutError("Planned development checkpoints did not finish")
        for name, run, step in pending[:]:
            model = RUNS / run / f"ppo-{step:05}.json"
            if not model.exists():
                continue
            learners = sum(
                not (RUNS / branch / "parity.json").exists()
                for branch in ["v3-control", "v3-champion-league"]
            )
            # The independent early-control tournament has two workers until complete.
            other_workers = 0 if complete("control-320") else 2
            jobs = max(2, args.cores - learners - other_workers)
            print(json.dumps({"starting": name, "arena_workers": jobs}), flush=True)
            with (RUNS / f"v3-development-{name}.log").open("a") as log:
                subprocess.run(
                    [
                        sys.executable,
                        "training/campaign_v3.py",
                        "--phase",
                        "development",
                        "--candidate",
                        name,
                        "--model",
                        str(model.relative_to(ROOT)),
                        "--jobs",
                        str(jobs),
                    ],
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            print(
                json.dumps(
                    {
                        "completed": name,
                        "scores": {
                            suite: json.loads(
                                (RESULTS / f"{name}-{suite}.json").read_text()
                            )["overall"]["winRate"]
                            for suite in ["standard", "expert", "team"]
                        },
                    }
                ),
                flush=True,
            )
            pending.remove((name, run, step))
        if pending:
            time.sleep(15)


if __name__ == "__main__":
    main()
