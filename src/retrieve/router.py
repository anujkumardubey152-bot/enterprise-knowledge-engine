import re


def route(question: str, ents) -> str:
    """Rule-based query router -> 'approval_path' | 'incident_owner' | 'neighborhood' | 'hybrid'."""
    ql = question.lower()
    if ents.services and re.search(r"approv|sign[- ]?off", ql):
        return "approval_path"
    if ents.incidents and re.search(r"\bown|responsible|maintain", ql) and "root cause" not in ql:
        return "incident_owner"
    if ents.services and re.search(r"depend|upstream|downstream", ql):
        return "neighborhood"
    return "hybrid"
