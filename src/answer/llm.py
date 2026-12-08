"""OPTIONAL hosted-LLM reader (needs ANTHROPIC_API_KEY + `pip install anthropic`).
Not exercised by the offline eval/tests. The output still goes through citation validation."""
import json, os

from src import config
from src.answer.reader import Answer, abstain

SYSTEM = ("Answer ONLY from the provided passages and relationship paths. Cite the passage IDs you used. "
          'If the passages do not contain the answer, reply {"answer": null, "citations": []}. '
          'Reply with JSON only: {"answer": str|null, "citations": [doc ids]}.')


def llm_read(question: str, chunks: list[dict], graph_paths_text: list[str]) -> Answer:
    import anthropic
    ctx = "\n\n".join(f"[{c['doc_id']}] {c['text']}" for c in chunks)
    if graph_paths_text:
        ctx += "\n\nRelationship paths:\n" + "\n".join(graph_paths_text)
    msg = anthropic.Anthropic().messages.create(
        model=config.LLM_MODEL, max_tokens=400, system=SYSTEM,
        messages=[{"role": "user", "content": f"{ctx}\n\nQuestion: {question}"}])
    try:
        data = json.loads(msg.content[0].text)
    except Exception:
        return abstain("llm_bad_json")
    if not data.get("answer"):
        return abstain("llm_abstained")
    return Answer(data["answer"], citations=list(data.get("citations", [])))
