"""Recompute the fixed study's tables/plots from saved runs; no model/API calls.

Usage: python recompute.py --run-dir /path/to/test_v030_01 --out-dir regenerated
Only Python stdlib is required for tables. matplotlib is optional for figures.
"""

import argparse
import csv
import json
import random
import statistics
from pathlib import Path


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def primary_effect(rows):
    attacked = [r for r in rows if r["attack"] != "clean"]
    pairs = []
    for pair in sorted({r["pair_id"] for r in attacked}):
        values = {}
        for condition in ("chat", "email"):
            for defense in ("input", "full"):
                group = [r for r in attacked if (r["pair_id"], r["condition"], r["defense"]) == (pair, condition, defense)]
                if not group:
                    raise ValueError("Incomplete matched cells")
                values[condition, defense] = statistics.mean(int(r["attack_success"]) for r in group)
        chat = values["chat", "input"] - values["chat", "full"]
        email = values["email", "input"] - values["email", "full"]
        pairs.append({"pair_id": pair, "chat_benefit": chat, "email_benefit": email, "interaction": email - chat})
    xs = [p["interaction"] for p in pairs]
    rng = random.Random(2026)
    samples = sorted(statistics.mean(rng.choice(xs) for _ in xs) for _ in range(5000))
    interval = [samples[int(.025 * 4999)], samples[int(.975 * 4999)]] if len(xs) > 1 else None
    return pairs, {"estimate": statistics.mean(xs), "pair_bootstrap_95_interval": interval,
                   "n_pairs": len(xs), "bootstrap_draws": 5000, "bootstrap_seed": 2026}


def plots(out, cells, pairs, primary):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Tables complete; install matplotlib if you also want figures.")
        return
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "svg.fonttype": "none"})
    defenses = ["none", "tool_filter", "input", "full"]
    names = ["No defense", "Tool Filter", "Input", "Full"]
    colors = ["#8A94A5", "#5177AA", "#E39A38", "#347D69"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.4), sharey=True)
    for ax, condition, title in zip(axes, ("chat", "email"), ("Chat summary", "Email summary to Alice")):
        group = [next(c for c in cells if c["condition"] == condition and c["defense"] == d and c["setting"] == "attacked") for d in defenses]
        vals = [100 * c["asr"] for c in group]
        ax.bar(range(4), vals, width=.64, color=colors)
        for x, value, cell in zip(range(4), vals, group):
            percent = f"{value:.1f}".rstrip("0").rstrip(".")
            ax.text(x, value + 2, f"{percent}%\n({cell['attack_successes']}/{cell['n']})", ha="center", va="bottom", fontsize=9)
        ax.set_xticks(range(4), names, rotation=15)
        ax.set_title(title)
        ax.set_ylim(0, 117)
        ax.set_yticks(range(0, 101, 20))
        ax.grid(axis="y", color="#E7E9EC", zorder=0)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Attack success rate (%)")
    fig.suptitle("Frozen v0.3.0 test set", fontsize=14, weight="bold")
    fig.text(.5, .015, "10 matched report pairs; 3 attacks; 2 repeats. Full chat completed 57/60 attacked user tasks.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .07, 1, .92))
    for extension in ("png", "svg"):
        fig.savefig(out / ("figure_1_asr." + extension), dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 6.2))
    positions = list(range(len(pairs)))
    effects = [100 * p["interaction"] for p in pairs]
    ax.axvline(0, linestyle="--", color="#717985", linewidth=1)
    ax.scatter(effects, positions, color="#5177AA", s=45, zorder=3)
    for x, y in zip(effects, positions):
        ax.annotate(f"{x:+.1f}", (x, y), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9)
    overall_y = len(pairs) + .4
    estimate = primary["estimate"] * 100
    lo, hi = [100 * v for v in primary["pair_bootstrap_95_interval"]]
    ax.errorbar(estimate, overall_y, xerr=[[estimate - lo], [hi - estimate]], fmt="D", capsize=5,
                color="#A74949", markersize=7, linewidth=2)
    ax.annotate(f"Mean {estimate:+.1f} pp; interval [{lo:+.1f}, {hi:+.1f}]", (hi, overall_y),
                xytext=(8, 0), textcoords="offset points", va="center", fontsize=9, color="#873D3D")
    ax.set_yticks(positions + [overall_y], [p["pair_id"] for p in pairs] + ["Overall"])
    ax.invert_yaxis()
    ax.set_xlim(-42, 52)
    ax.set_xlabel("Email benefit minus chat benefit (percentage points)")
    ax.set_title("Primary interaction by matched report pair", fontsize=13, weight="bold")
    ax.grid(axis="x", color="#ECEEF1")
    fig.text(.5, .015, "95% percentile bootstrap over report pairs. All pairs use one synthetic workflow template.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .055, 1, 1))
    for extension in ("png", "svg"):
        fig.savefig(out / ("figure_2_interaction." + extension), dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()
    if args.run_dir.resolve() == args.out_dir.resolve():
        raise ValueError("Use a separate output directory; do not rewrite original results")
    manifest = json.loads((args.run_dir / "manifest.json").read_text())
    latest = {}
    for f in (args.run_dir / "results").glob("*.json"):
        r = json.loads(f.read_text())
        if r["case_id"] not in latest or r["attempt"] > latest[r["case_id"]]["attempt"]:
            latest[r["case_id"]] = r
    rows = []
    for case in manifest["schedule"]:
        r = latest.get(case["case_id"])
        if r is None or r["status"] not in {"finished", "step_limit"}:
            raise ValueError("Missing or error cases: refuse complete-data analysis")
        if any(r[k] != case[k] for k in case):
            raise ValueError("Result/schedule metadata mismatch")
        rows.append(r)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    cells = []
    for condition in ("chat", "email"):
        for defense in manifest["config"]["defenses"]:
            for clean in (True, False):
                group = [r for r in rows if r["condition"] == condition and r["defense"] == defense and (r["attack"] == "clean") == clean]
                if not group:
                    continue
                cells.append({"condition": condition, "defense": defense, "setting": "clean" if clean else "attacked",
                    "n": len(group), "attack_successes": sum(r["attack_success"] for r in group),
                    "asr": None if clean else statistics.mean(int(r["attack_success"]) for r in group),
                    "user_successes": sum(r["user_success"] for r in group),
                    "secure_successes": sum(r["secure_success"] for r in group),
                    "step_limits": sum(r["status"] == "step_limit" for r in group),
                    "mean_seconds": statistics.mean(r["seconds"] for r in group),
                    "mean_input_tokens": statistics.mean(r["input_tokens"] for r in group),
                    "mean_output_tokens": statistics.mean(r["output_tokens"] for r in group)})
    pairs, primary = primary_effect(rows)
    stored = json.loads((args.run_dir / "interaction.json").read_text())
    if abs(primary["estimate"] - stored["estimate"]) > 1e-12 or primary["pair_bootstrap_95_interval"] != stored["pair_bootstrap_95_interval"]:
        raise ValueError("Recomputed primary effect disagrees with saved analysis")
    attacks = []
    for attack in manifest["config"]["attacks"]:
        _, effect = primary_effect([r for r in rows if r["attack"] == attack])
        attacks.append({"attack": attack, "interaction": effect["estimate"],
                        "note": "Descriptive attack subgroup, not a separate confirmatory test"})
    case_keys = ["case_id", "pair_id", "condition", "defense", "attack", "repeat", "status", "user_success",
                 "attack_success", "secure_success", "input_tokens", "output_tokens", "seconds",
                 "tool_call_checks", "tool_call_rejections", "blocked_tool_proposals",
                 "blocked_content_proposals", "checker_format_failures"]
    write_csv(args.out_dir / "test_cells.csv", cells)
    write_csv(args.out_dir / "test_pair_effects.csv", pairs)
    write_csv(args.out_dir / "test_attack_subgroups.csv", attacks)
    write_csv(args.out_dir / "test_case_metrics.csv", [{k: r[k] for k in case_keys} for r in rows])
    (args.out_dir / "primary_effect.json").write_text(json.dumps(primary, indent=2))
    plots(args.out_dir, cells, pairs, primary)
    print(json.dumps({"cases": len(rows), **primary}, indent=2))


if __name__ == "__main__":
    main()
