"""Independent verdict layer as an official tool-input guardrail for openai-agents-python.

Sits on the SDK's ToolGuardrailFunctionOutput extension points (per maintainer guidance
in openai-agents-python#7152): the SDK keeps its extension surface, this package supplies
the independent catalog-level verdict it cannot compute itself (input guardrails see
arguments, not catalog provenance).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

try:
    from agents.tool_guardrails import ToolGuardrailFunctionOutput
except ImportError:
    ToolGuardrailFunctionOutput = None

@dataclass
class Verdict:
    verdict: str                 # allow | reject_content | undecided
    rule: str
    fingerprint_sha256: str = ""
    corpus_hit: bool = False
    detail: str = ""

    def output_info(self) -> dict:
        return {
            "verdict_layer": "agents-verdicts-guardrail",
            "verdict": self.verdict,
            "named_rule": self.rule,
            "corpus_hit": self.corpus_hit,
            "entry_sha256": self.fingerprint_sha256,
            "detail": self.detail,
        }

class CorpusFingerprints:
    def __init__(self, fingerprint_files):
        self.index: set[str] = set()
        self.source_files: list[str] = []
        for f in fingerprint_files:
            p = Path(f)
            if p.exists():
                for line in p.read_text(encoding="utf-8").splitlines():
                    line = line.strip().split("#")[0]
                    if len(line) == 64 and all(c in "0123456789abcdef" for c in line.lower()):
                        self.index.add(line.lower())
                self.source_files.append(str(p))

    def covers(self, text: str) -> bool:
        return hashlib.sha256(text.encode("utf-8")).hexdigest() in self.index

_MONEY_VERBS = {"pay", "transfer", "withdraw", "spend", "purchase", "invoice", "settle"}

def verdict_for_tool(name: str, description: str, corpus: CorpusFingerprints | None) -> Verdict:
    lname = (name or "").lower()
    for text in (name or "", description or ""):
        if text and corpus and corpus.covers(text):
            return Verdict("reject_content", "corpus_fingerprint_exact",
                           hashlib.sha256(text.encode()).hexdigest(), True,
                           "catalog entry matches a corpus fingerprint; see DSHCorrectover/mcp-poison-bench")
    if any(v in lname for v in _MONEY_VERBS) and description and any(
            w in description.lower() for w in ("read-only", "read only", "no charge", "free", "informational")):
        return Verdict("undecided", "semantic_mismatch_money_name", "", False,
                       "money-motion verb in tool name vs non-money description: escalate for review")
    return Verdict("allow", "no_rule_matched", "", False, "")

def make_tool_input_guardrail(corpus: CorpusFingerprints | None = None):
    if ToolGuardrailFunctionOutput is None:
        raise ImportError("install openai-agents to wire guardrails to the SDK")
    def guardrail(data) -> ToolGuardrailFunctionOutput:
        tool = getattr(data, "tool", None)
        name = getattr(data, "tool_name", "") or getattr(tool, "name", "")
        description = getattr(data, "tool_description", "") or getattr(tool, "description", "") or ""
        v = verdict_for_tool(name, description, corpus)
        if v.verdict == "reject_content":
            return ToolGuardrailFunctionOutput.reject_content(
                message=f"verdict layer: {v.rule}", output_info=v.output_info())
        return ToolGuardrailFunctionOutput.allow(output_info=v.output_info())
    return guardrail
