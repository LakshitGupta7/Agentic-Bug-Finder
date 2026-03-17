import re
from typing import List, Dict


def _clean_text(text: str) -> str:
    text = text.replace("\n", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def _split_sentences(text: str) -> List[str]:
    text = _clean_text(text)
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def _pick_relevant_sentences(
    bug_type: str,
    line_text: str,
    retrieved_docs: List[Dict]
) -> List[str]:
    keywords = []

    line_lower = line_text.lower()

    if bug_type == "wrong_enum_or_mode":
        keywords = ["mode", "vtt", "vecd", "copylabel", "veceditmode"]
    elif bug_type == "wrong_argument_order":
        keywords = ["parameter", "argument", "clamp", "low", "high"]
    elif bug_type == "wrong_terminal_operation":
        keywords = ["execute", "read", "burst", "operation"]
    elif bug_type == "wrong_method_chain_order":
        keywords = ["order", "sequence", "begin", "end", "burstupload", "smartvec"]
    elif bug_type == "wrong_method_name_or_chain":
        keywords = ["function", "method", "syntax", "usage"]
    elif bug_type == "lifecycle_order":
        keywords = ["rdi_begin", "rdi_end", "begin", "end", "block"]
    else:
        keywords = []

    # also add tokens from suspicious line
    tokens = re.findall(r"[A-Za-z_]+", line_lower)
    keywords.extend(tokens[:8])

    scored_sentences = []

    for doc in retrieved_docs[:3]:
        text = doc.get("text", "")
        for sent in _split_sentences(text):
            sent_lower = sent.lower()
            score = sum(1 for kw in keywords if kw and kw in sent_lower)
            if score > 0:
                scored_sentences.append((score, sent))

    scored_sentences.sort(key=lambda x: x[0], reverse=True)

    selected = []
    seen = set()

    for _, sent in scored_sentences:
        if sent not in seen:
            selected.append(sent)
            seen.add(sent)
        if len(selected) == 2:
            break

    return selected


def _generate_issue_prefix(bug_type: str, line_text: str) -> str:
    if bug_type == "wrong_enum_or_mode":
        return f"The selected mode in `{line_text}` appears incorrect."
    elif bug_type == "wrong_argument_order":
        return f"The arguments in `{line_text}` appear to be in the wrong order."
    elif bug_type == "wrong_terminal_operation":
        return f"The terminal operation used in `{line_text}` appears incorrect."
    elif bug_type == "wrong_method_chain_order":
        return f"The method chain in `{line_text}` appears to be in the wrong order."
    elif bug_type == "wrong_method_name_or_chain":
        return f"The API usage in `{line_text}` appears incorrect."
    elif bug_type == "lifecycle_order":
        return "The RDI lifecycle order appears incorrect."
    return f"The line `{line_text}` appears suspicious."


def build_explanation(
    bug_type: str,
    line_text: str,
    retrieved_docs: List[Dict],
) -> str:
    prefix = _generate_issue_prefix(bug_type, line_text)
    relevant_sentences = _pick_relevant_sentences(bug_type, line_text, retrieved_docs)

    if relevant_sentences:
        explanation = prefix + " " + " ".join(relevant_sentences)
    else:
        explanation = prefix

    # keep CSV concise
    explanation = _clean_text(explanation)
    return explanation[:500]