import re

STOP = set("the a an of to for is are was were what which who how does do on in and or by with from that this it be as at its their can has have".split())
_TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_SUFFIX = re.compile(r"(ing|ed|es|al|s|e)$")


def _stem(t: str) -> str:
    return _SUFFIX.sub("", t) if t.isalpha() and len(t) > 4 else t


def tokenize(text: str) -> list[str]:
    """Lower-case tokens; hyphenated IDs/names are kept whole AND split into parts."""
    out = []
    for t in _TOKEN.findall(text.lower()):
        if t in STOP:
            continue
        if "-" in t:
            out.append(t)
            out.extend(_stem(p) for p in t.split("-") if p and p not in STOP)
        else:
            out.append(_stem(t))
    return out


def approx_tokens(text: str) -> int:
    return int(len(text.split()) * 1.3) + 1
