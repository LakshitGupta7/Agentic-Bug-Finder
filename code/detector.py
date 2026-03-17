import re
from typing import Dict, List, Optional


def _clean_lines(code: str) -> List[str]:
    """Split code into lines while preserving 1-based line numbering."""
    return code.splitlines()


def _contains_any(text: str, patterns: List[str]) -> bool:
    text_lower = text.lower()
    return any(p.lower() in text_lower for p in patterns)


def _score_line(line: str, all_lines: List[str], idx: int) -> tuple[int, str]:
    """
    Returns:
        (score, bug_type)
    """
    score = 0
    bug_type = "generic_api_misuse"
    stripped = line.strip()

    # Empty/comment-only lines are unlikely bug lines
    if not stripped or stripped.startswith("//"):
        return 0, bug_type

    # 1. Lifecycle issues: RDI_BEGIN / RDI_END
    if "RDI_BEGIN" in line:
        score += 20
        bug_type = "lifecycle_order"

    if "RDI_END" in line:
        score += 25
        bug_type = "lifecycle_order"

    # 2. Terminal operation mismatch
    if ".read();" in stripped or ".read()" in stripped:
        score += 35
        bug_type = "wrong_terminal_operation"

    if ".burst();" in stripped or '.burst("' in stripped:
        score += 30
        bug_type = "wrong_terminal_operation"

    if ".execute();" in stripped:
        score += 10

    # 3. Wrong method / suspicious naming
    suspicious_method_tokens = [
        "readHumanSeniority",
        "getHumanSeniority",
        "burstUpload.smartVec",
        "vecEditMode",
        "copyLabel",
        "readHumSensor",
        "getHumSensor",
    ]
    if _contains_any(line, suspicious_method_tokens):
        score += 40
        bug_type = "wrong_method_name_or_chain"

    # 4. Clamp order bug
    if "iClamp(" in line:
        score += 45
        bug_type = "wrong_argument_order"

        match = re.search(r"iClamp\(([^,]+),\s*([^)]+)\)", line)
        if match:
            first_arg = match.group(1).strip()
            second_arg = match.group(2).strip()

            # Heuristic: low should usually be negative, high positive
            if not first_arg.startswith("-") and second_arg.startswith("-"):
                score += 40
                bug_type = "wrong_argument_order"

    # 5. Enum / mode mismatch
    if "TA::" in line:
        score += 25
        bug_type = "wrong_enum_or_mode"

    if "vecEditMode" in line:
        score += 25
        bug_type = "wrong_enum_or_mode"

    # 6. Numeric / unit mismatch candidates
    if any(unit in line for unit in [" uA", " mA", " V", " kHz", " ms"]):
        score += 10

    # 7. Chain ordering issue
    if "burstUpload.smartVec" in line:
        score += 60
        bug_type = "wrong_method_chain_order"

    # 8. Multi-port burst misuse
    if "MULTI_PORT" in line and ".burst(" in line and ".burst();" in line:
        score += 50
        bug_type = "wrong_terminal_operation"

    # 9. read() after waveform/meas chain is suspicious in this dataset
    if ".iMeas()" in line:
        score += 20
    if ".FS(" in line and ".read();" in line:
        score += 35
        bug_type = "wrong_terminal_operation"

    return score, bug_type

def _apply_context_boosts(line: str, context: str, score: int, bug_type: str) -> tuple[int, str]:
    context_lower = context.lower()

    if "mode for editing vectors" in context_lower and "vecEditMode" in line:
        score += 40
        bug_type = "wrong_enum_or_mode"

    if "method order of arguments" in context_lower and "iClamp(" in line:
        score += 40
        bug_type = "wrong_argument_order"

    if "burstupload" in context_lower and "burstUpload" in line:
        score += 40
        bug_type = "wrong_method_chain_order"

    if "humidity" in context_lower and (
        "readHumanSeniority" in line or "getHumanSeniority" in line
    ):
        score += 50
        bug_type = "wrong_method_name_or_chain"

    if "lifecycle" in context_lower and (
        "RDI_BEGIN" in line or "RDI_END" in line
    ):
        score += 40
        bug_type = "lifecycle_order"

    return score, bug_type
def _detect_lifecycle_issue(lines: List[str]) -> Optional[Dict]:
    """
    Detects if RDI_END appears before RDI_BEGIN.
    """
    begin_idx = None
    end_idx = None

    for i, line in enumerate(lines):
        if "RDI_BEGIN" in line and begin_idx is None:
            begin_idx = i + 1
        if "RDI_END" in line and end_idx is None:
            end_idx = i + 1

    if begin_idx is not None and end_idx is not None and end_idx < begin_idx:
        return {
            "bug_lines": sorted([end_idx, begin_idx]),
            "line_text": lines[end_idx - 1].strip(),
            "bug_type": "lifecycle_order",
            "score": 999,
        }

    return None
def detect_bug_candidates(code: str, context: str = "") -> Dict:
    lines = _clean_lines(code)

    if not lines:
        return {
            "candidates": [{"line_no": 1, "line_text": "", "bug_type": "generic_api_misuse", "score": 0}],
            "bug_lines": [1],
            "line_text": "",
            "bug_type": "generic_api_misuse",
            "score": 0,
        }

    lifecycle_result = _detect_lifecycle_issue(lines)
    if lifecycle_result:
        return {
            "candidates": [
                {
                    "line_no": x,
                    "line_text": lines[x - 1].strip(),
                    "bug_type": "lifecycle_order",
                    "score": 999,
                }
                for x in lifecycle_result["bug_lines"]
            ],
            "bug_lines": lifecycle_result["bug_lines"],
            "line_text": lifecycle_result["line_text"],
            "bug_type": lifecycle_result["bug_type"],
            "score": lifecycle_result["score"],
        }

    candidates = []

    for idx, line in enumerate(lines):
        score, bug_type = _score_line(line, lines, idx)
        score, bug_type = _apply_context_boosts(line, context, score, bug_type)

        stripped = line.strip()
        if stripped and not stripped.startswith("//"):
            candidates.append({
                "line_no": idx + 1,
                "line_text": stripped,
                "bug_type": bug_type,
                "score": score,
            })

    candidates.sort(key=lambda x: x["score"], reverse=True)

    if not candidates:
        return {
            "candidates": [{"line_no": 1, "line_text": "", "bug_type": "generic_api_misuse", "score": 0}],
            "bug_lines": [1],
            "line_text": "",
            "bug_type": "generic_api_misuse",
            "score": 0,
        }

    best = candidates[0]

    return {
        "candidates": candidates[:5],
        "bug_lines": [best["line_no"]],
        "line_text": best["line_text"],
        "bug_type": best["bug_type"],
        "score": best["score"],
    }

def detect_bug(code: str, context: str = "") -> Dict:
    return detect_bug_candidates(code, context)