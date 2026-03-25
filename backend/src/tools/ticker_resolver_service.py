import re
import json
from typing import List, Dict, Any
from config import settings

_STOP = {
    "THE","AND","FOR","WITH","FROM","THIS","THAT","ON","IN","OF","AI","ETF","ABOUT","DEEP","DIVE","PERFORMANCE","GIVE","ME","WANT",
    # extra common words that produced false positives
    "OVER","VIEW","FUTURE","STOCK","MARKET","OUTLOOK","PLEASE"
}

# LLM initialization removed - not needed for basic ticker resolution
# If advanced LLM-based resolution is needed, it can be added here

def _heuristic_candidates(query: str) -> List[str]:
    pattern = re.compile(r"\b[A-Z]{1,5}\b")
    cands = []
    for m in pattern.findall(query.upper()):
        if m in _STOP:
            continue
        if len(m) == 1:  # avoid pronoun I etc.
            continue
        cands.append(m)
    seen = set()
    out = []
    for c in cands:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out

def _dedupe(seq: List[str]) -> List[str]:
    out: List[str] = []
    seen = set()
    for s in seq:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out
