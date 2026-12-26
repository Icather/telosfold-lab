"""Retain an explicit recipient as written. Never infer permission from a name."""
from __future__ import annotations

import json
import re


def recipient(idea: str) -> str:
    """High precision hint for common phrasing. Other wording stays intact for the model."""
    sentence = idea.strip().rstrip("。.!！")
    # Do not bind a fragment of a compound, hypothetical or negative request.
    if not sentence or re.search(r"[,，、。；;:：?!？！\n]|(?:不要|别给|如果|还是|或者|而非|只要)|\b(?:if|not|or|without|instead)\b",
                                 sentence, re.I):
        return ""
    patterns = (
        r"(?:请)?(?:为|给)(?P<scope>.+?)(?:各自|分别|都)?(?:装上|安装|加上|添加|增加|赋予|加载|加个|加)(?:一个|个|一份)?\S+",
        r"(?:please\s+)?(?:add|attach|give)\s+.+?\s+to\s+(?P<scope>[^.]+)",
        r"(?:please\s+)?give\s+(?P<scope>.+?)\s+(?:memory|offline access|undo|a preview)",
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, sentence, re.I)
        if not match:
            continue
        scope = match["scope"].strip()
        if scope and len(scope) <= 80 and not re.search(r"和|以及|(?:\band\b)|/|\\|[<>]", scope, re.I):
            return scope
    return ""


def guidance(idea: str) -> str:
    span = recipient(idea)
    hint = ("Likely addressee copied verbatim: " + json.dumps(span, ensure_ascii=False) + ".\n") if span else ""
    return hint + """Read the request as an assignment of capability to an object.
When the project leaves a choice of owner to the operator, the user IS that operator.
If the request names one of those levels, that settles ownership. Do not ask for
confirmation just because another level also exists. Use the project's own semantics
for what that owner can do. Do not expand permissions. A project/tool name alone
does not choose between two materially different owners within it. Only ask if the
missing decision would actually change who sees which result, or another consequential
outcome. Interpret the whole request, including corrections, over any extracted hint."""
