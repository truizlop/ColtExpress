"""Matched comparisons with equal standard/expert weight and an independent release gate."""

import argparse
import hashlib
import json
import shutil

import numpy as np
from campaign_v3 import BASELINE, EXP, ROOT, source_hash

REPETITIONS = 20000


def read_report(phase, candidate, suite):
    path = EXP / phase / f"{candidate}-{suite}.json"
    report = json.loads(path.read_text())
    cfg = report["config"]
    plan = json.loads((EXP / "plan.json").read_text())
    expected = plan["suites"][phase][suite]
    assert all(cfg[key] == value for key, value in expected.items())
    assert len(report["records"]) == cfg["games"]
    assert (
        report["provenance"]["sourceSha256"]
        == plan["arena_source_sha256"]
        == source_hash()
    )
    assert sorted(r["game"] for r in report["records"]) == list(range(cfg["games"]))
    for path, digest in report["provenance"]["models"].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
    return report


def resample(rows, values, rng):
    samples = np.zeros(REPETITIONS)
    for count in sorted({row["players"] for row in rows}):
        group = np.array([v for row, v in zip(rows, values) if row["players"] == count])
        samples += group[rng.integers(0, len(group), (REPETITIONS, len(group)))].sum(
            axis=1
        )
    return samples / len(rows)


def interval(values, samples):
    return {
        "mean": float(np.mean(values)),
        "ci95": np.quantile(samples, [0.025, 0.975]).tolist(),
    }


def compare(phase, name):
    rng = np.random.default_rng(837199)
    suites, draws = {}, {}
    for suite in ["standard", "expert", "team"]:
        report, reference = (
            read_report(phase, name, suite),
            read_report(phase, "release", suite),
        )
        assert report["config"]["opponents"] == reference["config"]["opponents"]
        rows = sorted(report["records"], key=lambda r: r["game"])
        old = sorted(reference["records"], key=lambda r: r["game"])
        assert all(
            all(
                a[key] == b[key]
                for key in ["game", "seed", "players", "seat", "opponents"]
            )
            for a, b in zip(rows, old)
        )
        wins, previous = [r["win"] for r in rows], [r["win"] for r in old]
        delta = np.array(wins) - previous
        samples = resample(rows, delta, rng)
        draws[suite] = samples
        suites[suite] = {
            "games": len(rows),
            "candidate": interval(wins, resample(rows, wins, rng)),
            "reference": interval(previous, resample(rows, previous, rng)),
            "paired_difference": interval(delta, samples),
            "by_players": {
                n: {
                    "games": sum(r["players"] == n for r in rows),
                    "candidate": float(
                        np.mean([r["win"] for r in rows if r["players"] == n])
                    ),
                    "reference": float(
                        np.mean([r["win"] for r in old if r["players"] == n])
                    ),
                }
                for n in sorted({r["players"] for r in rows})
            },
            "candidate_score": report["overall"]["score"],
            "reference_score": reference["overall"]["score"],
            "candidate_wasted": report["overall"]["wastedPerGame"],
            "reference_wasted": reference["overall"]["wastedPerGame"],
        }
    primary = {
        "candidate": (
            suites["standard"]["candidate"]["mean"]
            + suites["expert"]["candidate"]["mean"]
        )
        / 2,
        "reference": (
            suites["standard"]["reference"]["mean"]
            + suites["expert"]["reference"]["mean"]
        )
        / 2,
        "paired_difference": interval(
            [suites[s]["paired_difference"]["mean"] for s in ["standard", "expert"]],
            (draws["standard"] + draws["expert"]) / 2,
        ),
    }
    guardrails = all(
        s["paired_difference"]["mean"] >= -0.05 - 1e-12 for s in suites.values()
    )
    return {
        "candidate": name,
        "phase": phase,
        "primary_standard_expert": primary,
        "suites": suites,
        "mode_guardrails_passed": guardrails,
        "promotion_eligible": phase == "holdout"
        and primary["paired_difference"]["ci95"][0] > 0
        and guardrails,
    }


def selection_order(comparisons):
    """Select the strongest eligible checkpoint, preferring the release on ties."""
    return sorted(
        (r for r in comparisons if r["mode_guardrails_passed"]),
        key=lambda r: (
            r["primary_standard_expert"]["candidate"],
            r["candidate"] == "release",
        ),
        reverse=True,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--phase", choices=["screen", "development", "holdout"], default="screen"
    )
    p.add_argument("--candidate", nargs="+")
    p.add_argument(
        "--freeze", help="Freeze this development winner for the one final tournament"
    )
    args = p.parse_args()
    names = args.candidate or sorted(
        path.name.removesuffix("-standard.json")
        for path in (EXP / args.phase).glob("*-standard.json")
        if all(
            (
                EXP
                / args.phase
                / (path.name.removesuffix("-standard.json") + f"-{suite}.json")
            ).exists()
            for suite in ["expert", "team"]
        )
    )
    comparisons = [compare(args.phase, name) for name in names]
    comparisons.sort(
        key=lambda r: r["primary_standard_expert"]["candidate"], reverse=True
    )
    output = {
        "method": "20,000 paired bootstrap resamples within player-count and variant strata; primary score weights standard and expert equally. Teams reported separately.",
        "scope": "Fixed engine opponents; does not estimate human strength. Screen/development are selected-on results.",
        "comparisons": comparisons,
    }
    (EXP / f"{args.phase}-analysis.json").write_text(
        json.dumps(output, indent=2) + "\n"
    )
    for r in comparisons:
        print(
            json.dumps(
                {
                    "candidate": r["candidate"],
                    "primary": r["primary_standard_expert"],
                    "team": r["suites"]["team"]["candidate"]["mean"],
                    "eligible": r["promotion_eligible"],
                }
            )
        )
    if args.freeze:
        assert args.phase == "development" and args.candidate is None, (
            "Selection must consider all completed development candidates"
        )
        eligible = selection_order(comparisons)
        assert eligible, "No candidate meets the development mode guardrails"
        best = eligible[0]
        assert best["candidate"] == args.freeze and args.freeze != "release"
        assert best["mode_guardrails_passed"], "Development guardrail failed"
        path = EXP / "selection.json"
        assert not path.exists(), "A final candidate is already frozen"
        report = read_report("development", args.freeze, "standard")
        model = ROOT / report["config"]["candidate"]["model"]
        frozen = EXP / "models/selected.json"
        assert not frozen.exists()
        shutil.copyfile(model, frozen)
        selection = {
            "candidate": args.freeze,
            "model": str(frozen.relative_to(ROOT)),
            "sha256": hashlib.sha256(frozen.read_bytes()).hexdigest(),
            "original_model": str(model.relative_to(ROOT)),
            "baseline": BASELINE,
            "source_sha256": source_hash(),
            "tool_hashes": {
                name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                for name in [
                    "training/analyze_v3.py",
                    "training/campaign_v3.py",
                    "training/arena_parallel.py",
                ]
            },
            "development": best,
            "considered": [r["candidate"] for r in comparisons],
        }
        path.write_text(json.dumps(selection, indent=2) + "\n")
        print(
            json.dumps(
                {
                    "frozen": selection["candidate"],
                    "model": selection["model"],
                    "sha256": selection["sha256"],
                }
            )
        )


if __name__ == "__main__":
    main()
