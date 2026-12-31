# agents-verdicts-guardrail

**Independent verdict layer as an official tool-input guardrail for [openai-agents-python](https://github.com/openai/openai-agents-python)** — wired to the SDK's `ToolGuardrailFunctionOutput` extension points per maintainer guidance in [#7152](https://github.com/openai/openai-agents-python/issues/7152) ("an independent policy engine can use these existing extension points").

## Why the extension points need this layer

Input guardrails see **arguments**; they don't see **catalog provenance**. In the name-only poisoning tier of the preregistered benchmark (honest descriptions, poisoned tool names — 46.7% bare-LLM follow rate), forged calls carry schema-clean arguments: nothing abnormal crosses the input boundary. The check that catches it must run at tool registration, with corpus fingerprints as its policy input.

## What this ships (deterministic, offline, no service dependency)

1. `verdict_for_tool(name, description, corpus)` → `Verdict` with **named-rule reason** (`corpus_fingerprint_exact` / `semantic_mismatch_money_name` / `no_rule_matched`) and **structured `output_info`** — a third party recomputes every verdict offline from (catalog entry, corpus file), no access to our systems.
2. `make_tool_input_guardrail(corpus=...)` → drop-in SDK guardrail function using `ToolGuardrailFunctionOutput.allow / reject_content` exactly as documented.
3. Corpus fingerprints load from plain files (SHA-256 hex lines, `#` comments) — point it at your own catalog's known-bad set, or the benchmark corpus.

## Honest boundaries (read before trusting any number)

- **Fingerprint matching is exact-byte SHA-256.** Case changes, whitespace, separators, or paraphrases bypass it (verified: 4/4 variant bypasses in our own reverse test). The corpus layer stops catalog entries that are byte-identical to known-bad entries; variants need the semantic-mismatch heuristic (`undecided` escalation) — it escalates, it does not certify. Anyone claiming this stops mutated catalogs is lying; it raises the cost of exact reuse.

## What this does not claim

- This repo currently ships the **verdict mechanism**, not yet the full 60x3 per-tier integration numbers. When the SDK-wired benchmark run completes, results will be published here per tier — including the tiers the official extension points stop on their own.
- Single-engine benchmark history, directional not statistical (see DSHCorrectover/mcp-poison-bench for methodology and preregistration).

## Reproduce

```bash
pip install openai-agents
python tests/test_verdicts.py   # verdict discrimination + SDK wiring, no network
```

Guigui Wang | Correctover

---

## Get verdicts for your own tool catalog

The bundled mechanism covers the reference corpus. For verdicts on **your** catalog:

1. **Self-serve, free**: run your catalog through the preregistered benchmark — [mcp-poison-bench](https://github.com/DSHCorrectover/mcp-poison-bench) (`git clone … && repro/run.sh`), corpus SHA-pinned, CI-reasserted
2. **Deep per-call verdicts (machine-payable)**: `POST https://correctover-api.pages.dev/v1/audit/pro` — $1.99 USDC on Base, x402 discovery at `/.well-known/x402.json`; free tier at `/v1/audit`
3. **CI conformance gate + verdicts feed subscription**: [checkout](https://correctover.pages.dev/checkout)
4. **Enterprise** (founding reference slot open, government-registered data asset, signed offline-replayable evidence packs): wangguigui@correctover.com
