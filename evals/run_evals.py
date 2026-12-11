"""Score a triager against the labelled enquiries in evals/enquiries.jsonl.

    python -m evals.run_evals            # rules engine, no key needed
    python -m evals.run_evals --llm      # Claude (needs ANTHROPIC_API_KEY)
    python -m evals.run_evals --llm --min-category 0.85   # fail (exit 1) below a threshold, for CI
"""
import argparse
import json
import sys
from pathlib import Path

from app.models import Enquiry
from app.rules import triage_rules

DATA = Path(__file__).with_name("enquiries.jsonl")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--llm", action="store_true", help="use Claude instead of the rules engine")
    p.add_argument("--min-category", type=float, default=0.0, help="exit 1 if category accuracy is below this")
    a = p.parse_args()

    if a.llm:
        from app.llm import ClaudeTriager

        triager = ClaudeTriager()
    else:
        triager = triage_rules

    rows = [json.loads(line) for line in DATA.read_text().splitlines() if line.strip()]
    cat_ok = urg_ok = 0
    misses = []
    for r in rows:
        out = triager(Enquiry(text=r["text"]))
        c, u = out.category == r["category"], out.urgency == r["urgency"]
        cat_ok += c
        urg_ok += u
        if not (c and u):
            misses.append(f"  - {r['text'][:60]!r}: got {out.category}/{out.urgency}, want {r['category']}/{r['urgency']}")

    n = len(rows)
    cat_acc, urg_acc = cat_ok / n, urg_ok / n
    print(f"engine: {'claude' if a.llm else 'rules'}   cases: {n}")
    print(f"category accuracy: {cat_acc:.0%}   urgency accuracy: {urg_acc:.0%}")
    if misses:
        print("misses:")
        print("\n".join(misses))
    return 1 if cat_acc < a.min_category else 0


if __name__ == "__main__":
    sys.exit(main())
