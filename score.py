"""
给fanghuayuan.json中的电解液配方打分。

评分规则：
- 热力学稳定性维度（权重30%）：HOMO/LUMO
  - 同时存在HOMO和LUMO：各15%
  - 只有一个指标：该指标直接占30%
  - 两项均缺失：该配方从候选库中剔除
- 动力学传输维度（权重30%）：锂迁移数、扩散系数、离子电导率
  - 3项同时存在：各10%
  - 2项存在：各15%
  - 1项存在：该项直接占30%
  - 3项均缺失：剔除该配方
- 宏观电化学性能维度（权重40%）：initial CE、CE、initial capacity、capacity retention
  - 4项均等权重10%
  - 只要某项存在就参与打分，缺失则得0分

返回结果：配方得分列表。
"""

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from target_selection import select_expected_targets


THERMO_FIELDS = ["homo", "lumo"]
KINETIC_FIELDS = ["li_migration_number", "ionic_conductivity", "diffusion_coefficient"]
MACRO_FIELDS = ["initial_CE_value", "CE_value", "initial_capacity_value", "capacity_retention_value"]

FIELD_DIRECTIONS = {
    "homo": "minimize",
    "lumo": "maximize",
    "ionic_conductivity": "maximize",
    "li_migration_number": "target_1",
    "diffusion_coefficient": "maximize",
    "initial_CE_value": "maximize",
    "CE_value": "maximize",
    "initial_capacity_value": "maximize",
    "capacity_retention_value": "maximize",
}


def load_fanghuayuan_json(filepath: str = "fanghuayuan.json") -> List[Dict[str, Any]]:
    """加载fanghuayuan.json数据。"""
    path = Path(filepath)
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_first_non_none(record: Dict[str, Any], keys: Iterable[str]) -> Optional[Any]:
    for key in keys:
        if key in record and record[key] is not None:
            return record[key]
    return None


def extract_formulation_records(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """从JSON数据中抽取每个配方的评分记录。"""
    records: List[Dict[str, Any]] = []

    for paper in data:
        pdf_id = paper.get("pdf_id", "unknown_pdf")
        formulations = paper.get("formulation_list", []) or []
        other_list = paper.get("otherparameterslist", []) or []

        for formulation in formulations:
            formulation_name = formulation.get("formulation_name", "unknown_formulation")
            record_id = f"{pdf_id}||{formulation_name}"

            values: Dict[str, Any] = {
                "source_pdf": pdf_id,
                "formulation_name": formulation_name,
                "id": record_id,
            }

            # 直接读取配方内部可能存在的指标
            for field in THERMO_FIELDS + KINETIC_FIELDS + MACRO_FIELDS:
                if field in formulation:
                    values[field] = formulation[field]

            # 匹配对应的电池测试结果
            matched_other = None
            for other in other_list:
                if other.get("corresponding_formulation") == formulation_name:
                    matched_other = other
                    break

            if matched_other:
                test_results = matched_other.get("test_results") or []
                if test_results:
                    # 这里取第一个测试结果作为初始得分来源
                    result = test_results[0]
                    for field in MACRO_FIELDS:
                        if field in result:
                            values[field] = result[field]

            # 额外尝试从 formulation 或 paper 中读取其它可能的动力学数据
            # 目前只做简单抽取；后续可按实际字段名扩展
            if "diffusivity" in formulation:
                values["diffusion_coefficient"] = formulation["diffusivity"]
            if "diffusivity" in paper:
                values["diffusion_coefficient"] = paper["diffusivity"]

            records.append(values)

    return records


def rank_values(records: List[Dict[str, Any]], field: str, direction: str) -> Dict[str, int]:
    """根据字段值对记录排名，返回每个配方的排名。"""
    valid = [r for r in records if r.get(field) is not None]
    if not valid:
        return {}

    if direction == "maximize":
        sorted_records = sorted(valid, key=lambda item: item[field], reverse=True)
    elif direction == "minimize":
        sorted_records = sorted(valid, key=lambda item: item[field])
    elif direction == "target_1":
        sorted_records = sorted(valid, key=lambda item: abs(1.0 - float(item[field])))
    else:
        sorted_records = valid

    ranking = {}
    for idx, item in enumerate(sorted_records, start=1):
        ranking[item["id"]] = idx
    return ranking


def score_by_rank(rank: int, total: int, max_weight: float) -> float:
    """将排名转换为得分。"""
    if total <= 1:
        return max_weight
    ratio = 1.0 - (rank - 1) / (total - 1)
    return round(ratio * max_weight, 4)


def compute_scores(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """计算每个配方的评分列表。"""
    if not records:
        return []

    # 先对所有可能字段做排名
    rank_tables: Dict[str, Dict[str, int]] = {}
    for field, direction in FIELD_DIRECTIONS.items():
        rank_tables[field] = rank_values(records, field, direction)

    scored_results: List[Dict[str, Any]] = []

    for record in records:
        thermo_values = [record.get(field) for field in THERMO_FIELDS if record.get(field) is not None]
        if not thermo_values:
            # 缺失热力学理论支撑，剔除
            continue

        kinetic_values = [record.get(field) for field in KINETIC_FIELDS if record.get(field) is not None]
        if not kinetic_values:
            # 缺失动力学评估依据，剔除
            continue

        detail_scores: Dict[str, Any] = {}
        total_score = 0.0

        # 热力学稳定性评分
        thermo_available = [field for field in THERMO_FIELDS if record.get(field) is not None]
        if len(thermo_available) == 2:
            thermo_weights = {"homo": 15.0, "lumo": 15.0}
        elif len(thermo_available) == 1:
            thermo_weights = {thermo_available[0]: 30.0}
        else:
            thermo_weights = {}

        for field, weight in thermo_weights.items():
            rank = rank_tables.get(field, {}).get(record["id"], 1)
            score = score_by_rank(rank, len(rank_tables.get(field, {}) or {record["id"]: 1}), weight)
            detail_scores[field] = {"score": score, "weight": weight, "value": record.get(field)}
            total_score += score

        # 动力学传输评分
        kinetic_available = [field for field in KINETIC_FIELDS if record.get(field) is not None]
        if len(kinetic_available) == 3:
            kinetic_weights = {field: 10.0 for field in kinetic_available}
        elif len(kinetic_available) == 2:
            kinetic_weights = {field: 15.0 for field in kinetic_available}
        elif len(kinetic_available) == 1:
            kinetic_weights = {kinetic_available[0]: 30.0}
        else:
            kinetic_weights = {}

        for field, weight in kinetic_weights.items():
            rank = rank_tables.get(field, {}).get(record["id"], 1)
            score = score_by_rank(rank, len(rank_tables.get(field, {}) or {record["id"]: 1}), weight)
            detail_scores[field] = {"score": score, "weight": weight, "value": record.get(field)}
            total_score += score

        # 宏观电化学性能评分
        for field in MACRO_FIELDS:
            weight = 10.0
            value = record.get(field)
            if value is None:
                detail_scores[field] = {"score": 0.0, "weight": weight, "value": None}
                continue
            rank = rank_tables.get(field, {}).get(record["id"], 1)
            score = score_by_rank(rank, len(rank_tables.get(field, {}) or {record["id"]: 1}), weight)
            detail_scores[field] = {"score": score, "weight": weight, "value": value}
            total_score += score

        scored_results.append(
            {
                "id": record["id"],
                "source_pdf": record.get("source_pdf"),
                "formulation_name": record.get("formulation_name"),
                "total_score": round(total_score, 4),
                "detail_scores": detail_scores,
            }
        )

    scored_results.sort(key=lambda item: item["total_score"], reverse=True)
    return scored_results


def select_expected_target_file(filepath: str = "fanghuayuan_new.json") -> Dict[str, Any]:
    """从新版146条配方数据中选择论文预期的ED/EED/EDF/FD四个目标。"""
    data = load_fanghuayuan_json(filepath)
    return {
        "input_file": filepath,
        "input_record_count": sum(len(item.get("formulations", []) or []) for item in data),
        "selection_method": "composition_constrained_target_selection",
        "targets": select_expected_targets(data),
    }


def score_fanghuayuan_file(filepath: str = "fanghuayuan.json") -> List[Dict[str, Any]]:
    """直接对一个JSON文件中的配方进行评分。"""
    data = load_fanghuayuan_json(filepath)
    records = extract_formulation_records(data)
    return compute_scores(records)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="对fanghuayuan.json中的电解液配方进行初始打分")
    parser.add_argument("--input", default="fanghuayuan.json", help="fanghuayuan.json 文件路径")
    parser.add_argument("--output", default=None, help="可选输出 JSON 文件路径")
    parser.add_argument("--target-selection", action="store_true", help="按预期组成筛选ED、EED、EDF、FD四个目标配方")
    args = parser.parse_args()

    if args.target_selection:
        result_payload = select_expected_target_file(args.input)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as out_file:
                json.dump(result_payload, out_file, ensure_ascii=False, indent=2)
            print(f"目标配方筛选结果已保存到: {args.output}")
        else:
            for target in result_payload["targets"]:
                print(f"{target['target_id']}: {target['selection_status']} (matches={target['match_count']})")
        raise SystemExit(0)

    result_list = score_fanghuayuan_file(args.input)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as out_file:
            json.dump(result_list, out_file, ensure_ascii=False, indent=2)
        print(f"评分结果已保存到: {args.output}")
    else:
        for idx, result in enumerate(result_list, start=1):
            print(f"{idx}. {result['id']} total_score={result['total_score']}")
            for field, info in result["detail_scores"].items():
                print(f"   - {field}: score={info['score']} weight={info['weight']} value={info['value']}")
            print()
