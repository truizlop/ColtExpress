"""Replay a saved checkpoint's next batch without updating model parameters."""

import argparse
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists(), "Choose a new diagnostic output path"
    run = args.checkpoint.parent
    source = run / "trainer-source.py"
    provenance = json.loads((run / "provenance.json").read_text())
    for path, key in [
        (source, "trainer_sha256"),
        (run / "bridge-source.mjs", "bridge_sha256"),
    ]:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == provenance[key]
    spec = importlib.util.spec_from_file_location("frozen_trainer", source)
    trainer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trainer)
    saved = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    config = SimpleNamespace(**saved["config"])
    assert config.device == "cpu" and config.mode == "ppo"
    assert hasattr(config, "expert_fraction"), (
        "This diagnostic requires setup-reporting curriculum checkpoints"
    )
    expected = next(
        (
            json.loads(line)
            for line in (run / "train.log").read_text().splitlines()
            if line.startswith('{"iteration"')
            and json.loads(line)["iteration"] == saved["iteration"] + 1
        ),
        None,
    )
    assert expected is not None, "No recorded following batch to replay"
    expected_seeds = {
        (config.seed + saved["iteration"] * 1000003 + j * 7919) & 0xFFFFFFFF
        for j in range(config.batch)
    }
    plan = json.loads(Path("experiments/v3/plan.json").read_text())
    reserved = {
        (suite["seed"] + i * 31337) & 0xFFFFFFFF
        for phase in plan["suites"].values()
        for suite in phase.values()
        for i in range(suite["games"])
    }
    assert not expected_seeds.intersection(reserved)
    torch.set_num_threads(config.threads)
    net = trainer.PolicyV2(config.width)
    net.load_state_dict(saved["state_dict"])
    torch.set_rng_state(saved["torch_rng"])
    if hasattr(trainer, "SimulatorPool"):
        bridge = trainer.SimulatorPool(
            config.node, run / "bridge-source.mjs", getattr(config, "simulators", 1)
        )
    else:
        assert getattr(config, "simulators", 1) == 1
        bridge = trainer.Bridge(config.node, run / "bridge-source.mjs")
    try:
        anchors = config.anchor or []
        bridge.send(
            {
                "cmd": "pool",
                "paths": anchors + saved["pool"],
                "anchorCount": len(anchors),
            }
        )
        if config.planner_fraction:
            bridge.send({"cmd": "planner", "path": config.planner_model})
        data, games = trainer.collect(bridge, net, config, saved["iteration"], "cpu")
    finally:
        bridge.close()
    assert all(
        torch.equal(v, saved["state_dict"][k]) for k, v in net.state_dict().items()
    )
    assert len(data) == expected["decisions"] - saved["steps"]
    assert len(games) == expected["cumulative_games"] - saved["games"]
    by_episode = {g["episode"]: g for g in games}
    assert len(by_episode) == len(games)
    learner_share = np.mean(
        [
            sum(
                1 / len(g["winners"])
                for p in g["winners"]
                if g["policies"][p] == "learner"
            )
            / sum(p == "learner" for p in g["policies"])
            for g in games
        ]
    )
    assert abs(learner_share - expected["learner_winning_share"]) < 1e-12
    assert {g["seed"] for g in games} == expected_seeds
    decisions, trajectories, phases = Counter(), {}, Counter()
    for x in data:
        row = x["row"]
        g = by_episode[row["episode"]]
        key = f"{g['players']}-{'expert' if g['expert'] else 'standard'}"
        decisions[key] += 1
        phases[key, row["phase"]] += 1
        trajectories.setdefault(key, set()).add((row["episode"], row["player"]))
    coverage = Counter(
        f"{g['players']}-{'expert' if g['expert'] else 'standard'}" for g in games
    )
    assert all(coverage[k] == v for k, v in expected["games_by_setup"].items())
    result = {
        "scope": "One replayed training batch; diagnostic only. No optimization or new training games. Not an estimate of playing strength.",
        "diagnostic_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "runtime": {"torch": torch.__version__, "numpy": np.__version__},
        "checkpoint": str(args.checkpoint),
        "checkpoint_sha256": hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
        "source": provenance,
        "replayed_iteration": saved["iteration"] + 1,
        "recorded_counters_and_outcome_match": True,
        "parameters_unchanged": True,
        "reserved_seed_collisions": [],
        "games": len(games),
        "decisions": len(data),
        "setups": {
            key: {
                "games": coverage[key],
                "game_share": coverage[key] / len(games),
                "learner_trajectories": len(trajectories.get(key, set())),
                "decisions": decisions[key],
                "decision_share": decisions[key] / len(data),
                "decisions_by_phase": {
                    phase: count
                    for (setup, phase), count in sorted(phases.items())
                    if setup == key
                },
            }
            for key in sorted(coverage)
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
