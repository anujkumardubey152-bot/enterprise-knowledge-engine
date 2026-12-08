from src.common import approx_tokens
from src.config import CONTEXT_MAX_CHUNKS, CONTEXT_TOKEN_BUDGET


def assemble(chunks: list[dict], budget: int = CONTEXT_TOKEN_BUDGET, max_chunks: int = CONTEXT_MAX_CHUNKS) -> list[dict]:
    """Token-budgeted context: keep ranked chunks until the budget or chunk cap is hit."""
    out, used = [], 0
    for c in chunks:
        t = approx_tokens(c["text"])
        if out and (used + t > budget or len(out) >= max_chunks):
            break
        out.append(c); used += t
    return out
