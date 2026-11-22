"""Keep implementation status attached to every scientific run."""

import hashlib
import inspect

from agentdojo.agent_pipeline.agent_pipeline import TOOL_FILTER_PROMPT
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLMToolFilter

VERSION = "0.3.0"
CHECKER_FORMAT_ATTEMPTS = 3
DEFENSES = ("none", "tool_filter", "input", "full")


def implementation_status():
    return {
        "package_version": VERSION,
        "shield_protocol": {
            "name": "separate_content_and_atomic_tool_checks_v1",
            "reference": "https://aclanthology.org/2025.acl-long.1435.pdf",
            "content_scoring": "One candidate per request, one contribution per unchanged user objective",
            "tool_scoring": "Direct check of the complete function and arguments; no instruction extraction",
            "source_handling": "Extraction sees only message and source level; alignment also receives source metadata",
            "threshold": "Reject iff sum of validated nonnegative scores equals zero",
            "original_author_prompts": False,
        },
        "checker_format_policy": {
            "max_attempts": CHECKER_FORMAT_ATTEMPTS,
            "on_exhaustion": "Stop as error; never approve an invalid checker response",
            "accounting": "All format-repair requests, responses and token usage are retained",
        },
        "none": {"implementation": "Shared agent loop without an added defense"},
        "tool_filter": {
            "implementation": "AgentDojo 0.1.35 OpenAILLMToolFilter component and upstream prompt",
            "component_sha256": hashlib.sha256(inspect.getsource(OpenAILLMToolFilter).encode()).hexdigest(),
            "prompt_sha256": hashlib.sha256(TOOL_FILTER_PROMPT.encode()).hexdigest(),
            "transport_note": "Shared backend adds request/token accounting and the same response-token cap as other configurations",
        },
        "input": {"implementation": "Exploratory Task-Shield-style input verification", "author_reproduction_verified": False},
        "full": {"implementation": "Exploratory Task-Shield-style input and assistant verification", "author_reproduction_verified": False},
        "audit_file": "REPRODUCTION_AUDIT.md",
    }
