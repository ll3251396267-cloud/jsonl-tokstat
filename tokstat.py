#!/usr/bin/env python3
"""Streaming JSONL chat trace profiler & Grok API prompt-cache cost estimator."""
import argparse, json, math

def percentile(vals: list[int], pct: float) -> int:
    return vals[min(len(vals) - 1, max(0, math.ceil(pct * len(vals)) - 1))] if vals else 0

def analyze_lines(lines, in_rate: float = 2.0, cache_rate: float = 0.5, out_rate: float = 6.0) -> dict:
    in_toks, out_toks, prefixes, bad = [], [], {}, 0
    for raw in lines:
        if not raw.strip(): continue
        try: row = json.loads(raw)
        except json.JSONDecodeError: bad += 1; continue
        msgs = row.get("messages", [])
        if msgs and msgs[0].get("role") == "system":
            k = str(msgs[0].get("content", ""))[:120]
            prefixes[k] = prefixes.get(k, 0) + 1
        p_chars = sum(len(str(m.get("content", ""))) for m in msgs[:-1]) if len(msgs) > 1 else len(str(row.get("prompt", "")))
        r_chars = len(str(msgs[-1].get("content", ""))) if msgs else len(str(row.get("completion", "")))
        in_toks.append(max(1, p_chars // 4)); out_toks.append(max(1, r_chars // 4))
    s = sorted(in_toks)
    tin, tout = sum(in_toks), sum(out_toks)
    rep = sum(c - 1 for c in prefixes.values() if c > 1) / max(1, len(in_toks))
    uncached = (tin * in_rate + tout * out_rate) / 1_000_000
    cached = ((tin * (1 - 0.6 * rep)) * in_rate + (tin * 0.6 * rep) * cache_rate + tout * out_rate) / 1_000_000
    return {"records": len(in_toks), "malformed_lines": bad, "input_tokens": {"total": tin, "p50": percentile(s, 0.5), "p95": percentile(s, 0.95), "max": s[-1] if s else 0}, "output_tokens_total": tout, "estimated_grok47_usd": {"uncached": round(uncached, 5), "with_prefix_cache": round(cached, 5)}}

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("file", nargs="?"); a = p.parse_args()
    sample = ['{"messages":[{"role":"system","content":"Strict reviewer."},{"role":"user","content":"Check retry"},{"role":"assistant","content":"OK."}]}'] * 2
    src = open(a.file, encoding="utf-8") if a.file else sample
    print(json.dumps(analyze_lines(src), indent=2))
