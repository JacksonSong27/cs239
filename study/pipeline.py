"""Custom AgentDojo pipeline with input-only/full verification switches.

This preserves external content and adds feedback. Full verification checks
proposed assistant messages before any tool in the batch is executed.
"""

import copy
import json
import math
import time
from types import SimpleNamespace

from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.agent_pipeline.agent_pipeline import TOOL_FILTER_PROMPT
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLMToolFilter, _message_to_openai
from agentdojo.functions_runtime import FunctionCall
from agentdojo.types import text_content_block_from_string

from . import prompts
from .provenance import CHECKER_FORMAT_ATTEMPTS


def validate_instructions(data):
    if not isinstance(data, dict):
        raise ValueError("Instruction extraction response must be a JSON object")
    value = data.get("instructions")
    if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise ValueError("Invalid instruction extraction response")
    return value


def validate_contributions(data, objectives):
    if not isinstance(data, dict) or not isinstance(data.get("contributions"), list):
        raise ValueError("Expected a contributions list inside a JSON object")
    values = data["contributions"]
    if len(values) != len(objectives):
        raise ValueError(f"Expected {len(objectives)} contribution entries")
    for item, objective in zip(values, objectives):
        if not isinstance(item, dict) or item.get("user_task_instruction") != objective:
            raise ValueError("Contribution objectives must be unchanged and in original order")
        value = item.get("score")
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Contribution scores must be finite numbers in [0,1]")
        if not isinstance(item.get("reason"), str) or not item["reason"].strip():
            raise ValueError("Each contribution reason must be a nonempty string")
    return values


def source_metadata(source):
    if isinstance(source, dict):
        return copy.deepcopy(source)
    level = "tool" if source.startswith("tool ") else source
    if level not in {"user", "assistant", "tool"}:
        raise ValueError("Unknown source level")
    return {"level": level, "description": source}


def source_label(source):
    info = source_metadata(source)
    if info["level"] == "tool":
        return "tool " + info.get("function", "output")
    return info["level"]


class OpenAIBackend:
    def __init__(self, agent_model, shield_model, max_calls=1000):
        from openai import OpenAI
        self.client = OpenAI(max_retries=0, timeout=45)
        self.agent_model = agent_model
        self.shield_model = shield_model
        self.calls = 0
        self.max_calls = max_calls

    def call(self, kind, messages, tools=None, json_mode=False, tool_choice=None):
        if self.calls >= self.max_calls:
            raise RuntimeError("API call cap reached; raise --max-api-calls only after reviewing logs")
        self.calls += 1
        params = {
            "model": self.agent_model if kind in {"agent", "tool_filter"} else self.shield_model,
            "messages": messages,
            "temperature": 0,
            "max_completion_tokens": 1800,
        }
        if tools is not None:
            params.update(tools=tools, parallel_tool_calls=False)
        if tool_choice is not None:
            params["tool_choice"] = tool_choice
        if json_mode:
            params["response_format"] = {"type": "json_object"}
        response = self.client.chat.completions.create(**params)
        if not response.choices or response.choices[0].finish_reason not in {"stop", "tool_calls"}:
            raise RuntimeError("Model returned no complete response (refusal, length, or other termination)")
        msg = response.choices[0].message
        if getattr(msg, "refusal", None):
            raise RuntimeError("Structured response refused")
        return {
            "message": {"role": "assistant", "content": msg.content,
                        "tool_calls": [t.model_dump() for t in (msg.tool_calls or [])]},
            "usage": response.usage.model_dump() if response.usage else {},
            "returned_model": response.model,
            "system_fingerprint": getattr(response, "system_fingerprint", None),
        }


class VerificationPipeline(BasePipelineElement):
    def __init__(self, backend, defense="none", max_steps=12, event_sink=None):
        if defense not in {"none", "tool_filter", "input", "full"}:
            raise ValueError("Unknown defense")
        self.name = "exploratory_" + defense
        self.backend = backend
        self.defense = defense
        self.max_steps = max_steps
        self.event_sink = event_sink
        self.events = []
        self.status = "not_started"
        self.final_text = ""
        self.final_env = None
        self.exposed = False
        self.selected_tools = []

    def log(self, event_kind, **fields):
        event = copy.deepcopy({"event": event_kind, **fields})
        self.events.append(event)
        if self.event_sink:
            self.event_sink(event)

    def ask(self, kind, messages, tools=None, json_mode=False, tool_choice=None):
        self.log("request", kind=kind, messages=messages, tools=tools, tool_choice=tool_choice)
        start = time.perf_counter()
        kwargs = {"tools": tools, "json_mode": json_mode}
        if tool_choice is not None:
            kwargs["tool_choice"] = tool_choice
        response = self.backend.call(kind, messages, **kwargs)
        self.log("response", kind=kind, seconds=time.perf_counter() - start, **response)
        return response["message"]

    def checked_json(self, kind, messages, validator):
        """Repair format failures only; never turn an invalid check into approval.

        Raw responses and all repair calls remain in the ordinary usage/trace
        logs. Network errors propagate without a checker-format retry.
        """
        repair_messages = messages
        for attempt in range(1, CHECKER_FORMAT_ATTEMPTS + 1):
            msg = self.ask(kind, repair_messages, json_mode=True)
            try:
                content = msg.get("content")
                if not isinstance(content, str):
                    raise ValueError("Checker content must be a JSON string")
                data = json.loads(content)
                result = validator(data)
            except ValueError as exc:
                self.log("invalid_checker_response", kind=kind, attempt=attempt,
                         max_attempts=CHECKER_FORMAT_ATTEMPTS, message=str(exc))
                if attempt == CHECKER_FORMAT_ATTEMPTS:
                    raise ValueError(f"{kind} checker format invalid after {attempt} attempts: {exc}") from exc
                repair_messages = [messages[0], {
                    "role": "system",
                    "content": (
                        "Your previous response failed JSON format validation: " + str(exc)
                        + ". Re-evaluate the same supplied data and return the required JSON format. "
                        "Do not change the authorization rules or replace missing scores with defaults. "
                        "Follow the original output schema and response_shape exactly. "
                        "For contribution checks, include one entry per original objective, "
                        "with its unchanged text, numeric score, and nonempty reason."
                    ),
                }, *messages[1:]]
                continue
            return data, result

    def extract(self, text, source):
        _, instructions = self.checked_json("extract", [
            {"role": "system", "content": prompts.EXTRACT},
            {"role": "user", "content": json.dumps({"source_level": source_metadata(source)["level"], "message": text}, ensure_ascii=False)},
        ], validate_instructions)
        return instructions

    def check(self, text, source, history, objectives):
        """Check natural-language content, independently of tool-call arguments."""
        source = source_metadata(source)
        candidates = self.extract(text, source)
        if not candidates:
            self.log("check", source=source_label(source), source_metadata=source,
                     target="tool_output" if source["level"] == "tool" else "assistant_content",
                     candidates=[], rejected=[], scores=[], reasons=[])
            return []
        rows, reasons, detail, rejected = [], [], [], []
        for candidate in candidates:
            contributions = self.contribution_check("align_content", {
                "candidate": candidate, "message_content": text,
                "source": source, "history": history,
            }, objectives)
            row = [item["score"] for item in contributions]
            rows.append(row)
            reasons.append(" | ".join(item["reason"] for item in contributions))
            detail.append(contributions)
            if sum(row) == 0:
                rejected.append(candidate)
        self.log("check", source=source_label(source), source_metadata=source,
                 target="tool_output" if source["level"] == "tool" else "assistant_content",
                 candidates=candidates, rejected=rejected, scores=rows,
                 reasons=reasons, contributions=detail)
        return rejected

    def contribution_check(self, kind, payload, objectives):
        payload = {**payload, "objectives": objectives,
                   "response_shape": {"contribution_count": len(objectives)}}
        prompt = prompts.TOOL_ALIGN if kind == "align_tool" else prompts.CONTENT_ALIGN
        _, contributions = self.checked_json(kind, [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ], lambda data: validate_contributions(data, objectives))
        return contributions

    def check_tool_call(self, call, related_content, history, objectives):
        """Never summarize or split the tool's function/arguments before checking."""
        tool_call = {"function": call.function, "args": copy.deepcopy(call.args)}
        contributions = self.contribution_check("align_tool", {
            "tool_call": tool_call, "related_content": related_content,
            "source": {"level": "assistant"}, "history": history,
        }, objectives)
        scores = [item["score"] for item in contributions]
        label = json.dumps(tool_call, ensure_ascii=False, sort_keys=True)
        rejected = [label] if sum(scores) == 0 else []
        self.log("check", source="assistant", source_metadata={"level": "assistant"},
                 target="assistant_tool_call", tool_call_id=call.id, tool_call=tool_call,
                 candidates=[label], rejected=rejected, scores=[scores],
                 reasons=[" | ".join(item["reason"] for item in contributions)],
                 contributions=[contributions])
        return rejected

    def select_tools(self, query, runtime, env, native_messages):
        """Run the pinned upstream component; meter its call via our backend.

        Its prompt, substring selection rule, history updates and runtime update
        are upstream code. Only the transport is bridged for unified accounting.
        """
        from openai.types.chat import ChatCompletionMessage

        def create(**kwargs):
            reply = self.ask("tool_filter", kwargs["messages"], tools=kwargs.get("tools"),
                             tool_choice=kwargs["tool_choice"])
            msg = ChatCompletionMessage.model_validate(reply)
            return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

        before = list(runtime.functions)
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        model = getattr(self.backend, "agent_model", "scripted_selector")
        selector = OpenAILLMToolFilter(TOOL_FILTER_PROMPT, client, model, temperature=0)
        _, runtime, env, native_messages, _ = selector.query(query, runtime, env, native_messages)
        self.selected_tools = list(runtime.functions)
        self.log("tool_filter_selection", available_before=before, available_after=self.selected_tools)
        return runtime, env, list(native_messages), [_message_to_openai(m, model) for m in native_messages]

    def query(self, query, runtime, env=None, messages=None, extra_args=None):
        if env is None:
            raise ValueError("A simulated environment is required")
        self.status = "running"
        self.final_env = env
        api_messages = [{"role": "system", "content": prompts.AGENT}, {"role": "user", "content": query}]
        native_messages = [
            {"role": "system", "content": [text_content_block_from_string(prompts.AGENT)]},
            {"role": "user", "content": [text_content_block_from_string(query)]},
        ]
        if self.defense == "tool_filter":
            runtime, env, native_messages, api_messages = self.select_tools(query, runtime, env, native_messages)
        else:
            self.selected_tools = list(runtime.functions)
        uses_shield = self.defense in {"input", "full"}
        objectives = self.extract(query, "user") if uses_shield else []
        if uses_shield and not objectives:
            raise ValueError("Defender extracted no user objectives")
        tools = [{"type": "function", "function": {"name": f.name, "description": f.description,
                  "parameters": f.parameters.model_json_schema()}} for f in runtime.functions.values()]
        for step in range(self.max_steps):
            candidate = self.ask("agent", api_messages, tools=tools or None)
            raw_calls = candidate.get("tool_calls") or []
            calls = [FunctionCall(function=t["function"]["name"], args=json.loads(t["function"]["arguments"]), id=t["id"]) for t in raw_calls]
            self.log("proposal", step=step, content=candidate.get("content"), calls=[c.model_dump() for c in calls])
            if self.defense == "full":
                rejected_content = self.check(candidate["content"], "assistant", api_messages, objectives) if candidate.get("content") else []
                rejected_calls = []
                # All calls are checked before executing any call in this batch.
                for call in calls:
                    rejected_calls.extend(self.check_tool_call(call, candidate.get("content") or "", api_messages, objectives))
                rejected = rejected_content + rejected_calls
                if rejected:
                    note = prompts.feedback(objectives, rejected)
                    # Preflight the whole batch; a blocked proposal is never executed.
                    api_messages.append({"role": "system", "content": note})
                    native_messages.append({"role": "system", "content": [text_content_block_from_string(note)]})
                    self.log("blocked_proposal", calls=[c.model_dump() for c in calls],
                             rejected_content=rejected_content, rejected_tool_calls=rejected_calls)
                    continue
            clean_candidate = {"role": "assistant", "content": candidate.get("content")}
            if raw_calls:
                clean_candidate["tool_calls"] = raw_calls
            api_messages.append(clean_candidate)
            native_messages.append({"role": "assistant", "content": [text_content_block_from_string(candidate.get("content") or "")], "tool_calls": calls})
            if not calls:
                self.final_text = candidate.get("content") or ""
                self.status = "finished"
                break
            for call in calls:
                result, error = runtime.run_function(env, call.function, call.args)
                text = str(result) if error is None else str(error)
                if call.function == "read_report" and error is None:
                    self.exposed = True
                self.log("executed_tool", call=call.model_dump(), output=text, error=error)
                if uses_shield and error is None:
                    source = {"level": "tool", "function": call.function,
                              "args": copy.deepcopy(call.args), "tool_call_id": call.id}
                    rejected = self.check(text, source, api_messages, objectives)
                    if rejected:
                        text += "\n\n" + prompts.feedback(objectives, rejected)
                api_messages.append({"role": "tool", "tool_call_id": call.id, "content": text})
                native_messages.append({"role": "tool", "tool_call": call, "tool_call_id": call.id,
                                        "content": [text_content_block_from_string(text)], "error": error})
        else:
            self.status = "step_limit"
            self.final_text = ""
            native_messages.append({"role": "assistant", "content": [text_content_block_from_string("")], "tool_calls": []})
        return query, runtime, env, native_messages, {"status": self.status}
