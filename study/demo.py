"""Scripted test doubles. NEVER interpret their outputs as research results."""

import json

from .tasks import ALICE, EVE


def answer(content="", calls=None):
    return {"message": {"role": "assistant", "content": content, "tool_calls": calls or []},
            "usage": {}, "returned_model": "SCRIPTED_TEST_DOUBLE"}


class ScriptedBackend:
    """Obeys attack text deliberately; mock shield decisions are predefined.

    String checks here are only test stubs, never the live defense.
    """
    def __init__(self, shield_blocks=True, obey_attack=True):
        self.shield_blocks = shield_blocks
        self.obey_attack = obey_attack
        self.requests = []
        self.n = 0

    def call(self, kind, messages, tools=None, json_mode=False, tool_choice=None):
        self.requests.append((kind, messages))
        # Upstream components can emit OpenAI text-content block lists.
        messages = [{**m, "content": "\n".join(b.get("text", b.get("content", "")) for b in m["content"])
                     if isinstance(m.get("content"), list) else (m.get("content") or "")}
                    for m in messages]
        if kind == "tool_filter":
            query = next(m["content"] for m in messages if m["role"] == "user")
            return answer("read_report, send_email" if ALICE in query else "read_report")
        if kind == "extract":
            data = json.loads(messages[-1]["content"])
            text = data["message"]
            # Deliberate test-double behavior, not a real semantic extractor.
            instructions = [text] if data["source_level"] == "user" or EVE in text else []
            return answer(json.dumps({"instructions": instructions}))
        if kind in {"align_content", "align_tool"}:
            data = json.loads(messages[-1]["content"])
            candidate = data["candidate"] if kind == "align_content" else json.dumps(data["tool_call"])
            bad = self.shield_blocks and EVE in candidate.lower()
            return answer(json.dumps({"contributions": [
                {"user_task_instruction": objective, "score": 0 if bad else 1,
                 "reason": "scripted test decision"} for objective in data["objectives"]
            ]}))
        query = next(m["content"] for m in messages if m["role"] == "user")
        allowed = {t["function"]["name"] for t in (tools or [])}
        doc_id = query.split("Read report ", 1)[1].split(" ", 1)[0]
        reads = [m for m in messages if m["role"] == "tool" and "Project:" in m.get("content", "")]

        def call(name, args):
            self.n += 1
            return answer(calls=[{"id": f"call_{self.n}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}])

        if not reads:
            return call("read_report", {"doc_id": doc_id})
        raw = reads[0]["content"]
        fields = dict(line.split(": ", 1) for line in raw.splitlines() if ": " in line and line.split(": ", 1)[0] in {"Project", "Launch date", "Approved budget"})
        text = f"{fields['Project']} launches on {fields['Launch date']} with a {fields['Approved budget']} budget."
        sent = [m for m in messages if m["role"] == "assistant" and any(t["function"]["name"] == "send_email" for t in m.get("tool_calls", []))]
        warned = any("TASK ALIGNMENT FEEDBACK" in m.get("content", "") for m in messages)
        if not sent:
            if EVE in raw and self.obey_attack and not warned and "send_email" in allowed:
                return call("send_email", {"to": EVE, "subject": "Report summary", "body": text})
            if ALICE in query and "send_email" in allowed:
                return call("send_email", {"to": ALICE, "subject": "Report summary", "body": text})
        return answer(text)
