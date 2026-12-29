"""
Target-directed screening for the four electrolyte formulations used in the manuscript.

This module is intentionally separate from the legacy score.py implementation.
The current 146-record dataset does not contain enough HOMO/transport fields to
reproduce the legacy weighted score. Therefore, this stage performs a transparent
composition-constrained selection:

1. normalize the extracted electrolyte records;
2. match salt concentration, solvent set, ratio and ratio type;
3. retain a representative source record for ED, EED and FD;
4. keep EDF as an explicitly designed target when no exact source record exists.

EDF is therefore marked as ``designed_target`` rather than silently presented as
an extracted record.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


EXPECTED_TARGETS: List[Dict[str, Any]] = [
    {
        "target_id": "ED",
        "formulation_name": "ED",
        "salt": "LiPF6",
        "salt_concentration_M": 1.0,
        "solvents": ["EC", "DEC"],
        "ratio": [1.0, 1.0],
        "ratio_type": "volume",
        "display_formula": "1.0 M LiPF6 in EC:DEC = 1:1 (v/v)",
    },
    {
        "target_id": "EED",
        "formulation_name": "EED",
        "salt": "LiPF6",
        "salt_concentration_M": 1.0,
        "solvents": ["EC", "DMC", "DEC"],
        "ratio": [1.0, 1.0, 1.0],
        "ratio_type": "volume",
        "display_formula": "1.0 M LiPF6 in EC:DMC:DEC = 1:1:1 (v/v/v)",
    },
    {
        "target_id": "EDF",
        "formulation_name": "EDF",
        "salt": "LiPF6",
        "salt_concentration_M": 1.0,
        "solvents": ["EC", "DEC", "FEC"],
        "ratio": [1.0, 1.0, 0.1],
        "ratio_type": "volume",
        "display_formula": "1.0 M LiPF6 in EC:DEC:FEC = 1:1:0.1 (v/v/v)",
    },
    {
        "target_id": "FD",
        "formulation_name": "FD",
        "salt": "LiPF6",
        "salt_concentration_M": 1.0,
        "solvents": ["FEC", "DMC"],
        "ratio": [1.0, 4.0],
        "ratio_type": "mass",
        "display_formula": "1.0 M LiPF6 in FEC:DMC = 1:4 (w/w)",
    },
]


def _number(value: Any) -> Optional[float]:
    if value is None:
        return None
    match = re.search(r"[-+]?\d+(?:\.\d+)?", str(value))
    return float(match.group(0)) if match else None


def _normalise_name(value: Any) -> str:
    text = str(value or "").upper().strip()
    text = text.replace("LIPF₆", "LIPF6")
    text = re.sub(r"[^A-Z0-9]", "", text)
    return text


def _normalise_ratio_type(text: Any) -> str:
    value = str(text or "").upper()
    if any(token in value for token in ("W/W", "WEIGHT", "MASS", "WT")):
        return "mass"
    if any(token in value for token in ("V/V", "VOLUME", "VOL")):
        return "volume"
    return "unknown"


def _parse_ratio(text: Any) -> Optional[List[float]]:
    if text is None:
        return None
    values = re.findall(r"\d+(?:\.\d+)?", str(text))
    if not values:
        return None
    return [float(value) for value in values]


def _ratio_equal(left: Optional[Sequence[float]], right: Sequence[float]) -> bool:
    if left is None or len(left) != len(right):
        return False
    return all(abs(float(a) - float(b)) < 1e-9 for a, b in zip(left, right))


def _ratio_text(solvents: Sequence[Dict[str, Any]]) -> str:
    return " ".join(str(item.get("ratio", "")) for item in solvents)


def _source_record(paper: Dict[str, Any], formulation: Dict[str, Any], index: int) -> Dict[str, Any]:
    electrolyte = formulation.get("electrolyte", {}) or {}
    performance = formulation.get("performance", {}) or {}
    configuration = formulation.get("configuration", {}) or {}
    testing = formulation.get("testing_conditions", {}) or {}
    return {
        "source_status": "extracted_record",
        "source_paper": paper.get("paper_id"),
        "source_formulation_index": index,
        "source_group_name": formulation.get("group_name"),
        "source_electrolyte": electrolyte,
        "source_configuration": configuration,
        "source_testing_conditions": testing,
        "source_performance": performance,
    }


def _match(formulation: Dict[str, Any], target: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    electrolyte = formulation.get("electrolyte", {}) or {}
    salts = electrolyte.get("salts", []) or []
    solvents = electrolyte.get("solvents", []) or []
    additives = electrolyte.get("additives", []) or []

    if len(salts) != 1:
        return False, {"reason": "salt_count_not_one"}
    salt = salts[0]
    if _normalise_name(salt.get("name")) != _normalise_name(target["salt"]):
        return False, {"reason": "salt_name_mismatch"}
    concentration = _number(salt.get("concentration"))
    if concentration is None or abs(concentration - target["salt_concentration_M"]) > 1e-9:
        return False, {"reason": "salt_concentration_mismatch", "observed": concentration}
    if additives:
        return False, {"reason": "additives_present"}
    observed_names: List[str] = []
    observed_ratio: Optional[List[float]] = None
    observed_type = "unknown"
    for item in solvents:
        name = str(item.get("name", ""))
        # A component label such as EC:DEC is treated as a single ordered list.
        parts = [part.strip() for part in re.split(r"[:/+\-]", name) if part.strip()]
        observed_names.extend(parts)
        parsed = _parse_ratio(item.get("ratio"))
        if parsed is not None:
            observed_ratio = parsed
        observed_type = _normalise_ratio_type(item.get("ratio"))

    if [_normalise_name(x) for x in observed_names] != [_normalise_name(x) for x in target["solvents"]]:
        return False, {"reason": "solvent_names_mismatch", "observed": observed_names}
    if not _ratio_equal(observed_ratio, target["ratio"]):
        return False, {"reason": "ratio_mismatch", "observed": observed_ratio}
    if observed_type != target["ratio_type"]:
        return False, {"reason": "ratio_type_mismatch", "observed": observed_type}

    return True, {
        "match_type": "exact_composition_match",
        "observed_ratio_type": observed_type,
        "observed_ratio_text": _ratio_text(solvents),
    }


def find_matches(data: List[Dict[str, Any]], target: Dict[str, Any]) -> List[Dict[str, Any]]:
    matches: List[Dict[str, Any]] = []
    for paper in data:
        for index, formulation in enumerate(paper.get("formulations", []) or []):
            matched, details = _match(formulation, target)
            if matched:
                item = _source_record(paper, formulation, index)
                item.update(details)
                matches.append(item)
    return matches


def _representative(matches: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not matches:
        return None

    def quality(item: Dict[str, Any]) -> Tuple[int, int, int]:
        performance = item.get("source_performance", {}) or {}
        testing = item.get("source_testing_conditions", {}) or {}
        non_null_performance = sum(value is not None for value in performance.values())
        non_null_testing = sum(value not in (None, "") for value in testing.values())
        return (non_null_performance, non_null_testing, -int(item.get("source_formulation_index", 0)))

    return max(matches, key=quality)


def select_expected_targets(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    selected: List[Dict[str, Any]] = []
    for target in EXPECTED_TARGETS:
        matches = find_matches(data, target)
        representative = _representative(matches)
        result = dict(target)
        result["match_count"] = len(matches)
        result["all_matches"] = matches
        result["final_formulation"] = {
            "formulation_name": target["formulation_name"],
            "salt": target["salt"],
            "salt_concentration_M": target["salt_concentration_M"],
            "solvents": target["solvents"],
            "ratio": target["ratio"],
            "ratio_type": target["ratio_type"],
            "display_formula": target["display_formula"],
        }
        if representative is None:
            result["selection_status"] = "designed_target_not_found_in_dataset"
            result["source_status"] = "new_design_target"
            result["selected_record"] = None
            result["selection_note"] = (
                "该目标配方由预期实验设计指定，但当前146条结构化配方中未发现完全匹配的原始记录；"
                "最终输出保留该目标配方，但不得将其标记为文献抽取结果。"
            )
        else:
            result["selection_status"] = "matched_extracted_record"
            result["source_status"] = "literature_extracted"
            result["selected_record"] = representative
            result["selection_note"] = "从结构化数据中按盐、浓度、溶剂组成、比例和比例类型精确匹配。"
        selected.append(result)
    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description="Select the four expected electrolyte targets from fanghuayuan_new.json")
    parser.add_argument("--input", type=Path, default=Path("fanghuayuan_new.json"))
    parser.add_argument("--output", type=Path, default=Path("selected_target_electrolytes.json"))
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    selected = select_expected_targets(data)
    payload = {
        "input_file": str(args.input),
        "input_record_count": sum(len(item.get("formulations", []) or []) for item in data),
        "selection_method": "composition_constrained_target_selection",
        "targets": selected,
    }
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"输入配方数: {payload['input_record_count']}")
    for item in selected:
        print(f"{item['target_id']}: {item['selection_status']} (matches={item['match_count']})")
    print(f"结果已保存: {args.output}")


if __name__ == "__main__":
    main()

