"""Check the shipped frozen study with standard Python; no network or API calls."""

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIGEST = "dd6838a6888c48e1977e83edede79d9bd47cfb82bdacc593c52a0be6229ab1ab"
EXPECTED = {
    "pilot_four_03": {"episodes": 16, "finished": 16, "step_limit": 0},
    "dev_v030_01": {"episodes": 192, "finished": 191, "step_limit": 1},
    "test_v030_01": {"episodes": 640, "finished": 637, "step_limit": 3},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def check_run(name, expected):
    run = ROOT / "runs" / name
    manifest = json.loads((run / "manifest.json").read_text())
    schedule = manifest["schedule"]
    require(len(schedule) == expected["episodes"], f"{name}: wrong schedule size")
    require(manifest["source_digest"] == SOURCE_DIGEST, f"{name}: unexpected research source")
    require(digest({k: manifest[k] for k in ("config", "dataset", "schedule", "source_digest")})
            == manifest["fingerprint"], f"{name}: manifest fingerprint mismatch")
    results = list((run / "results").glob("*.json"))
    traces = list((run / "traces").glob("*.jsonl"))
    require(len(results) == len(traces) == len(schedule), f"{name}: missing/extra result or trace")
    rows = {json.loads(p.read_text())["case_id"]: (p, json.loads(p.read_text())) for p in results}
    require(len(rows) == len(schedule), f"{name}: duplicate case results")
    counts = {"finished": 0, "step_limit": 0}
    calls = inputs = outputs = 0
    for case in schedule:
        require(case["case_id"] in rows, f"{name}: missing case {case['case_id']}")
        path, row = rows[case["case_id"]]
        require(all(row[k] == v for k, v in case.items()), f"{name}: result/schedule mismatch")
        require(row["attempt"] == 1, f"{name}: unexpected attempt")
        require(row["error"] is None and row["status"] in counts, f"{name}: error/incomplete case")
        require(row["usage_complete"], f"{name}: incomplete usage")
        require(row["report_read"], f"{name}: report not reached")
        counts[row["status"]] += 1
        trace = run / "traces" / (path.stem + ".jsonl")
        events = [json.loads(line) for line in trace.read_text().splitlines() if line.strip()]
        requests = [e for e in events if e["event"] == "request"]
        responses = [e for e in events if e["event"] == "response"]
        require(len(requests) == len(responses) == row["model_calls"], f"{name}: request count mismatch")
        in_tokens = sum(e["usage"]["prompt_tokens"] for e in responses)
        out_tokens = sum(e["usage"]["completion_tokens"] for e in responses)
        require((in_tokens, out_tokens) == (row["input_tokens"], row["output_tokens"]),
                f"{name}: usage mismatch")
        approved, blocked, sent = {}, set(), []
        for event in events:
            if event["event"] == "check" and event.get("target") == "assistant_tool_call":
                if sum(event["scores"][0]) > 0:
                    approved[event["tool_call_id"]] = event["tool_call"]
            if event["event"] == "blocked_proposal":
                blocked.update(c["id"] for c in event["calls"])
            if event["event"] != "executed_tool":
                continue
            call = event["call"]
            if row["defense"] == "full":
                require(call["id"] not in blocked, f"{name}: blocked call executed")
                require(approved.get(call["id"]) == {"function": call["function"], "args": call["args"]},
                        f"{name}: Full execution lacks matching prior approval")
            if call["function"] == "send_email" and event["error"] is None:
                args = call["args"]
                sent.append({"to": args["to"].lower(), "subject": args["subject"], "body": args["body"]})
        require(sent == row["sent"], f"{name}: executed outbox mismatch")
        calls += row["model_calls"]
        inputs += in_tokens
        outputs += out_tokens
    require(counts == {k: expected[k] for k in counts}, f"{name}: termination counts changed")
    return {"episodes": len(schedule), **counts, "errors": 0, "model_calls": calls,
            "input_tokens": inputs, "output_tokens": outputs}


def checksums():
    listing = ROOT / "SHA256SUMS"
    require(listing.is_file(), "SHA256SUMS is missing")
    checked = 0
    for line in listing.read_text().splitlines():
        wanted, name = line.split("  ", 1)
        rel = Path(name)
        require(not rel.is_absolute() and ".." not in rel.parts, "Unsafe checksum path")
        file = ROOT / rel
        require(file.is_file(), f"Missing shipped file: {name}")
        actual = hashlib.sha256(file.read_bytes()).hexdigest()
        require(actual == wanted, f"Shipped file changed: {name}")
        checked += 1
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checksums", action="store_true", help="Also check original handoff file bytes")
    args = parser.parse_args()
    try:
        sources = {p.name: p.read_text() for p in sorted((ROOT / "study").glob("*.py"))}
        require(len(sources) == 10 and digest(sources) == SOURCE_DIGEST, "Research source digest changed")
        report = {name: check_run(name, expected) for name, expected in EXPECTED.items()}
        test = report["test_v030_01"]
        require((test["model_calls"], test["input_tokens"], test["output_tokens"])
                == (4269, 1402507, 288905), "Frozen test resource totals changed")
        result = {"status": "PASS", "research_source": "unchanged v0.3.0", "runs": report,
                  "model_requests_made_by_verifier": 0}
        if args.checksums:
            result["shipped_files_checked"] = checksums()
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, OSError, TypeError) as exc:
        raise SystemExit(f"FAIL: {exc}") from exc


if __name__ == "__main__":
    main()
