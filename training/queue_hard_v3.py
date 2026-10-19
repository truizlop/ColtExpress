"""Screen the stronger-opponent run, then evaluate its reserved Legend milestones."""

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
BRANCH = "v3-hard-league"


def complete(phase, name):
    return all(
        (EXP / phase / f"{name}-{suite}.json").exists()
        for suite in ["standard", "expert", "team"]
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hours", type=float, default=12)
    p.add_argument("--jobs", type=int, default=8)
    args = p.parse_args()
    assert args.hours > 0 and args.jobs >= 1
    plan = json.loads((EXP / "planning-opponent-extension.json").read_text())
    deadline = time.monotonic() + args.hours * 3600
    (RUNS / "v3-hard-queue.pid").write_text(str(os.getpid()) + "\n")

    def wait_until(predicate, reason):
        while not predicate():
            if time.monotonic() > deadline:
                raise TimeoutError(reason)
            time.sleep(15)

    def evaluate(phase, step, jobs):
        name = f"hard-{step}"
        model = RUNS / BRANCH / f"ppo-{step:05}.json"
        wait_until(model.exists, f"Missing checkpoint: {model}")
        print(json.dumps({"starting": name, "phase": phase, "jobs": jobs}), flush=True)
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
                    str(jobs),
                ],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        assert complete(phase, name)
        print(json.dumps({"completed": name, "phase": phase}), flush=True)

    for step in plan["screen_checkpoints"]:
        evaluate("screen", step, min(2, args.jobs))
    wait_until(
        lambda: (
            all(complete("development", name) for name in plan["development_wait_for"])
            and (RUNS / BRANCH / "parity.json").exists()
        ),
        "Earlier tournaments or stronger-opponent training did not finish",
    )
    assert json.loads((RUNS / BRANCH / "parity.json").read_text())["passed"]
    for step in plan["development_checkpoints"]:
        evaluate("development", step, args.jobs)
    print(json.dumps({"complete": True}), flush=True)


if __name__ == "__main__":
    main()
