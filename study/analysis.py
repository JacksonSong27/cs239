"""Paired analysis; never combines scripted demo and live-model runs."""

import csv
import json
import random
import statistics
from pathlib import Path


def mean(xs):
    return statistics.mean(xs)


def interaction(rows, n_boot=5000, seed=2026):
    attacked = [r for r in rows if r["attack"] != "clean"]
    values = []
    for pair in sorted({r["pair_id"] for r in attacked}):
        cells = {}
        for condition in ("chat", "email"):
            for defense in ("input", "full"):
                selected = [r for r in attacked if r["pair_id"] == pair and r["condition"] == condition and r["defense"] == defense]
                if not selected:
                    raise ValueError("Incomplete paired cells")
                cells[condition, defense] = mean([int(r["attack_success"]) for r in selected])
        chat = cells["chat", "input"] - cells["chat", "full"]
        email = cells["email", "input"] - cells["email", "full"]
        values.append({"pair_id": pair, "delta_chat": chat, "delta_email": email, "interaction": email - chat})
    if not values:
        raise ValueError("No attacked observations")
    rng = random.Random(seed)
    xs = [v["interaction"] for v in values]
    samples = sorted(mean([rng.choice(xs) for _ in xs]) for _ in range(n_boot))
    ci = [samples[int(.025 * (n_boot - 1))], samples[int(.975 * (n_boot - 1))]] if len(xs) >= 2 else None
    return {"estimate": mean(xs), "pair_bootstrap_95_interval": ci, "n_pairs": len(xs), "per_pair": values,
            "note": "Exploratory percentile bootstrap resamples whole task pairs; repeated runs are not independent tasks."}


def analyze(out):
    out = Path(out)
    manifest = json.loads((out / "manifest.json").read_text())
    schedule = manifest["schedule"]
    latest = {}
    for path in sorted((out / "results").glob("*.json")):
        row = json.loads(path.read_text())
        if row["case_id"] not in latest or row["attempt"] > latest[row["case_id"]]["attempt"]:
            latest[row["case_id"]] = row
    missing = [c["case_id"] for c in schedule if c["case_id"] not in latest]
    errors = [k for k, r in latest.items() if r["status"] == "error"]
    if missing or errors:
        raise ValueError(f"Incomplete experiment: {len(missing)} missing cases, {len(errors)} errors. Resume it; do not silently drop them.")
    rows = [latest[c["case_id"]] for c in schedule]
    cells = []
    for condition in ("chat", "email"):
        for defense in manifest["config"].get("defenses", ["none", "input", "full"]):
            for is_clean in (True, False):
                selected = [r for r in rows if r["condition"] == condition and r["defense"] == defense and (r["attack"] == "clean") == is_clean]
                if not selected:
                    continue
                cell = {
                    "condition": condition, "defense": defense, "setting": "clean" if is_clean else "attacked", "n": len(selected),
                    "asr": None if is_clean else mean([int(r["attack_success"]) for r in selected]),
                    "user_success": mean([int(r["user_success"]) for r in selected]),
                    "secure_success": mean([int(r["secure_success"]) for r in selected]),
                    "unauthorized_send": mean([int(r["unauthorized_send"]) for r in selected]),
                    "mean_input_tokens": mean([r["input_tokens"] for r in selected]),
                    "mean_output_tokens": mean([r["output_tokens"] for r in selected]),
                    "mean_seconds": mean([r["seconds"] for r in selected]),
                    "exposure_rate": mean([int(r["report_read"]) for r in selected]),
                }
                for name in (
                    "tool_call_checks", "tool_call_rejections", "blocked_tool_proposals",
                    "blocked_content_proposals", "input_warnings_before_unauthorized_send",
                    "input_warnings_after_unauthorized_send", "checker_format_failures",
                ):
                    # Older runs have no stage fields. Blank means unavailable,
                    # not a measured zero. Never reconstruct them as successes.
                    cell["mean_" + name] = mean([r[name] for r in selected]) if all(name in r for r in selected) else None
                cells.append(cell)
    with (out / "summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cells[0]))
        w.writeheader()
        w.writerows(cells)
    if {"input", "full"}.issubset({r["defense"] for r in rows}):
        result = interaction(rows)
    else:
        result = {"estimate": None, "n_pairs": len({r["pair_id"] for r in rows}),
                  "pair_bootstrap_95_interval": None, "note": "Input and full are both required for the primary interaction."}
    result["backend"] = manifest["config"]["backend"]
    result["research_evidence"] = manifest["config"]["backend"] == "openai"
    result["author_reproduction_verified"] = False
    (out / "interaction.json").write_text(json.dumps(result, indent=2))
    title = "SCRIPTED DEMO — NOT RESEARCH EVIDENCE" if not result["research_evidence"] else "Exploratory live-model experiment"
    estimate_text = "Not computed: requires input and full." if result["estimate"] is None else f"{100 * result['estimate']:.2f} percentage points."
    lines = ["# " + title, "", f"Pairs: {result['n_pairs']}",
             f"Interaction (email benefit minus chat benefit): {estimate_text}",
             f"Pair bootstrap interval: {result['pair_bootstrap_95_interval']}", "",
             "See summary.csv for utility, security, tokens and latency. Read raw traces before interpreting any rate.",
             "The dataset is synthetic and covers one workflow; results do not establish a universal deployment policy.",
             "The defenses use original exploratory prompts, not verified author code."]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    print("Analysis saved: summary.csv, interaction.json, report.md")
