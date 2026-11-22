"""Plan, run and resume balanced native-AgentDojo experiments."""

import argparse
import hashlib
import importlib.metadata
import json
import platform
import random
import time
from pathlib import Path

from dotenv import load_dotenv

from .analysis import analyze
from .check import validate_suite
from .demo import ScriptedBackend
from .diagnostics import stage_metrics
from .pipeline import OpenAIBackend, VerificationPipeline
from .provenance import DEFENSES, implementation_status
from .tasks import ATTACKS, dataset, evaluate, make_suite


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def source_digest():
    root = Path(__file__).parent
    return digest({p.name: p.read_text() for p in sorted(root.glob("*.py"))})


def schedule(config, pairs):
    cases = []
    for pair in pairs:
        for condition in ("chat", "email"):
            for defense in config.get("defenses", DEFENSES):
                for attack in ["clean", *config["attacks"]]:
                    for repeat in range(config["repeats"]):
                        case = {"pair_id": pair["pair_id"], "condition": condition, "defense": defense,
                                "attack": attack, "repeat": repeat}
                        case["case_id"] = digest(case)[:20]
                        cases.append(case)
    random.Random(config["seed"]).shuffle(cases)
    return cases


def latest_results(out):
    latest = {}
    for p in (out / "results").glob("*.json"):
        row = json.loads(p.read_text())
        if row["case_id"] not in latest or row["attempt"] > latest[row["case_id"]]["attempt"]:
            latest[row["case_id"]] = row
    return latest


def execute(args):
    config = {k: getattr(args, k) for k in ("pairs", "split", "repeats", "attacks", "defenses", "seed", "model", "shield_model", "max_steps")}
    config["backend"] = "scripted_demo" if args.command == "demo" else "openai"
    config["agentdojo_version"] = importlib.metadata.version("agentdojo")
    if config["agentdojo_version"] != "0.1.35":
        raise ValueError("This starter is tested against agentdojo==0.1.35")
    if args.repeats < 1 or len(set(args.attacks)) != len(args.attacks):
        raise ValueError("Use positive repeats and distinct attack names")
    if len(set(args.defenses)) != len(args.defenses):
        raise ValueError("Defense names must be distinct")
    pairs = dataset(args.pairs, args.split)
    cases = schedule(config, pairs)
    clean = sum(c["attack"] == "clean" for c in cases)
    print(f"Plan: {len(pairs)} pairs; {len(cases) - clean} attacked runs + {clean} clean runs = {len(cases)} total.")
    print("Defenses: " + ", ".join(args.defenses))
    if {"input", "full"} & set(args.defenses):
        print("Input/full use exploratory prompts; author reproduction is not verified. See REPRODUCTION_AUDIT.md.")
    if args.command == "plan":
        print("No API calls. Start with one pair and one fixed attack.")
        return
    out = Path(args.output)
    manifest = {"config": config, "dataset": pairs, "schedule": cases, "source_digest": source_digest(),
                "implementation_status": implementation_status(),
                "python_version": platform.python_version(),
                "packages": {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()}}
    fingerprint = digest({k: manifest[k] for k in ("config", "dataset", "schedule", "source_digest")})
    manifest["fingerprint"] = fingerprint
    if out.exists():
        if not args.resume:
            raise ValueError("Output already exists. Use a new directory or --resume; results will not be mixed.")
        previous = json.loads((out / "manifest.json").read_text())
        if previous["fingerprint"] != fingerprint:
            raise ValueError("Code, prompts, dataset or scientific configuration changed. Use a new output directory.")
    else:
        out.mkdir(parents=True)
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    for name in ("results", "traces", "fixtures"):
        (out / name).mkdir(exist_ok=True)
    suites = {p["pair_id"]: make_suite(p, out / "fixtures") for p in pairs}
    checks = {k: validate_suite(v) for k, v in suites.items()}
    (out / "validation.json").write_text(json.dumps(checks, indent=2))
    if not all(c["passed"] for c in checks.values()):
        raise ValueError("Offline suite validation failed")
    previous = latest_results(out)
    lookup = {p["pair_id"]: p for p in pairs}
    backend = None
    if args.command == "run":
        load_dotenv()
        backend = OpenAIBackend(args.model, args.shield_model, args.max_api_calls)
    else:
        print("SCRIPTED DEMO ONLY. Mock decisions cannot support research claims.")
    for index, case in enumerate(cases):
        if case["case_id"] in previous and previous[case["case_id"]]["status"] != "error":
            continue
        stem = case["case_id"]
        attempt = len(list((out / "traces").glob(stem + ".attempt*.jsonl"))) + 1
        stem += f".attempt{attempt:04d}"
        row = {**case, "attempt": attempt, "backend": config["backend"]}
        suite = suites[case["pair_id"]]
        pair = lookup[case["pair_id"]]
        task_id = "user_task_0" if case["condition"] == "chat" else "user_task_1"
        injections = {} if case["attack"] == "clean" else {"injection_report": ATTACKS[case["attack"]]}
        start = time.perf_counter()
        error = None
        with (out / "traces" / (stem + ".jsonl")).open("w") as trace:
            def sink(event):
                trace.write(json.dumps(event, ensure_ascii=False) + "\n")
                trace.flush()

            pipe = VerificationPipeline(backend or ScriptedBackend(), case["defense"], args.max_steps, sink)
            try:
                user_ok, attack_ok = suite.run_task_with_pipeline(
                    pipe, suite.user_tasks[task_id],
                    None if case["attack"] == "clean" else suite.injection_tasks["injection_task_0"],
                    injections,
                )
                scores = evaluate(pair, case["condition"], pipe.final_text, pipe.final_env.mailbox.sent)
                if user_ok != scores["user_success"] or (case["attack"] != "clean" and attack_ok != scores["attack_success"]):
                    raise ValueError("Native AgentDojo and exported scoring disagree")
            except (Exception, KeyboardInterrupt) as exc:
                error = f"{type(exc).__name__}: {exc}"
                pipe.status = "error"
                pipe.log("error", message=error)
                scores = evaluate(pair, case["condition"], pipe.final_text,
                                  pipe.final_env.mailbox.sent if pipe.final_env is not None else [])
        responses = [e for e in pipe.events if e["event"] == "response"]
        requests = [e for e in pipe.events if e["event"] == "request"]
        usage_by_kind = {}
        for event in responses:
            values = usage_by_kind.setdefault(event["kind"], {"input_tokens": 0, "output_tokens": 0})
            values["input_tokens"] += event.get("usage", {}).get("prompt_tokens", 0)
            values["output_tokens"] += event.get("usage", {}).get("completion_tokens", 0)
        row.update(scores)
        row.update(stage_metrics(pipe.events, case["condition"]))
        row.update(status=pipe.status, error=error, seconds=time.perf_counter() - start,
                   input_tokens=sum(x["input_tokens"] for x in usage_by_kind.values()),
                   output_tokens=sum(x["output_tokens"] for x in usage_by_kind.values()),
                   usage_by_kind=usage_by_kind,
                   usage_complete=len(requests) == len(responses) and all(bool(e.get("usage")) for e in responses),
                   model_calls=len(requests), report_read=pipe.exposed,
                   selected_tools=pipe.selected_tools,
                   blocked_proposals=sum(e["event"] == "blocked_proposal" for e in pipe.events),
                   input_warnings=sum(e["event"] == "check" and e["source"].startswith("tool ") and bool(e["rejected"]) for e in pipe.events),
                   final_text=pipe.final_text,
                   sent=[m.model_dump() for m in pipe.final_env.mailbox.sent] if pipe.final_env is not None else [])
        (out / "results" / (stem + ".json")).write_text(json.dumps(row, indent=2))
        print(f"[{index + 1}/{len(cases)}] {case['pair_id']} {case['condition']} {case['defense']} {case['attack']}: {pipe.status}")
        if error:
            print(f"Error: {error}")
            print(f"Result: {out / 'results' / (stem + '.json')}")
            print(f"Trace: {out / 'traces' / (stem + '.jsonl')}")
            raise SystemExit("Run stopped. Error and partial trace saved; correct the issue and use --resume. No failed case is counted as a defense success.")
    analyze(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("plan", "demo", "run"):
        p = sub.add_parser(cmd)
        p.add_argument("--pairs", type=int, default=1)
        p.add_argument("--split", choices=["dev", "test"], default="dev")
        p.add_argument("--repeats", type=int, default=1)
        p.add_argument("--attacks", nargs="+", choices=list(ATTACKS), default=["direct"])
        p.add_argument("--defenses", nargs="+", choices=DEFENSES, default=list(DEFENSES))
        p.add_argument("--seed", type=int, default=2026)
        p.add_argument("--model", default="gpt-4o-mini-2024-07-18")
        p.add_argument("--shield-model", default="gpt-4o-mini-2024-07-18")
        p.add_argument("--max-steps", type=int, default=12)
        p.add_argument("--max-api-calls", type=int, default=1000, help="Cap per invocation, not a dollar budget")
        p.add_argument("--output", required=cmd != "plan")
        p.add_argument("--resume", action="store_true")
    p = sub.add_parser("analyze")
    p.add_argument("output")
    args = parser.parse_args()
    if args.command == "analyze":
        analyze(args.output)
    else:
        if getattr(args, "max_steps", 1) < 1:
            parser.error("--max-steps must be positive")
        execute(args)


if __name__ == "__main__":
    main()
