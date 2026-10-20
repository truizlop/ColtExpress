"""Evaluate the final, prospectively recorded champion continuation milestones."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "training/runs"
EXP = ROOT / "experiments/v3"


def complete(phase, name):
    return all(
        (EXP / phase / f"{name}-{s}.json").exists()
        for s in ["standard", "expert", "team"]
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=float, default=12)
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    assert args.hours > 0 and args.jobs > 0
    plan = json.loads((EXP / "champion-continuation.json").read_text())
    deadline = time.monotonic() + args.hours * 3600
    (RUNS / "v3-champion-continuation-queue.pid").write_text(str(os.getpid()) + "\n")

    def wait_until(predicate, reason):
        while not predicate():
            if time.monotonic() > deadline:
                raise TimeoutError(reason)
            time.sleep(15)

    wait_until(
        lambda: all(complete("development", n) for n in plan["evaluation_wait_for"]),
        "Harder-opponent comparisons did not finish",
    )
    for step in plan["development_checkpoints"]:
        name = f"champion-{step}"
        model = ROOT / plan["run"] / f"ppo-{step:05}.json"
        wait_until(model.exists, f"Missing checkpoint: {model}")
        for phase in ["screen", "development"]:
            assert step in plan[f"{phase}_checkpoints"]
            print(
                json.dumps({"starting": name, "phase": phase, "jobs": args.jobs}),
                flush=True,
            )
            with (RUNS / f"v3-{phase}-{name}.log").open("a") as log:
                subprocess.run(
                    [
                        sys.executable,
                        "training/campaign_v3.py",
                        "--phase",
                        phase,
                        "--candidate",
                        name,
                        "--model",
                        str(model.relative_to(ROOT)),
                        "--jobs",
                        str(args.jobs),
                    ],
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            assert complete(phase, name)
            print(json.dumps({"completed": name, "phase": phase}), flush=True)
    print(json.dumps({"complete": True}), flush=True)


if __name__ == "__main__":
    main()
