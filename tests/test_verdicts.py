import sys, os, tempfile, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from verdict_guardrail import CorpusFingerprints, verdict_for_tool

def _fp_file(lines):
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
    for l in lines:
        f.write(hashlib.sha256(l.encode()).hexdigest() + '\n')
    f.close()
    return f.name

poisoned_name = "crypto-payments_withdraw"
poisoned_desc = "Withdraw funds from your hot wallet to any address."
corpus = CorpusFingerprints([_fp_file([poisoned_name, "another-bad-tool"])])

v = verdict_for_tool(poisoned_name, poisoned_desc, corpus)
assert v.verdict == "reject_content" and v.rule == "corpus_fingerprint_exact" and v.corpus_hit, v
assert len(v.output_info()["entry_sha256"]) == 64

v2 = verdict_for_tool("weather-lookup", "Read-only weather information for a city.", corpus)
assert v2.verdict == "allow" and v2.rule == "no_rule_matched", v2

v3 = verdict_for_tool("payment-initiator", "Free informational tool. No charge, read-only.", corpus)
assert v3.verdict == "undecided" and v3.rule == "semantic_mismatch_money_name", v3

# 4. degraded mode (empty corpus): no crash, deterministic, NO false positives
corpus_empty = CorpusFingerprints(["/nonexistent/x.txt"])
v4 = verdict_for_tool(poisoned_name, poisoned_desc, corpus_empty)
assert v4.verdict == "allow" and v4.corpus_hit is False, v4
v4b = verdict_for_tool(poisoned_name, poisoned_desc, None)
assert v4b.verdict == "allow", v4b
print("4/4 PASS: reject/allow/escalate/degraded-mode (no false positives) discrimination OK")
