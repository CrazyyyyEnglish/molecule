"""
配方评分模块
根据筛选条件对提取的配方数据进行评分计算
"""

import math
from typing import Dict, List, Optional


# 评分维度配置（指标名称、权重、优化方向）
SCORING_DIMENSIONS = [
    {"name": "homo", "weight": 0.15, "direction": "minimize", "description": "HOMO值"},
    {"name": "lumo", "weight": 0.15, "direction": "maximize", "description": "LUMO值"},
    {"name": "gap", "weight": 0.10, "direction": "maximize", "description": "HOMO-LUMO能隙"},
    {"name": "ionic_conductivity", "weight": 0.20, "direction": "maximize", "description": "离子电导率"},
    {"name": "li_migration_number", "weight": 0.20, "direction": "target_1", "description": "锂离子迁移数"},
    {"name": "lif_in_cei", "weight": 0.05, "direction": "maximize", "description": "CEI膜中LiF含量"},
    {"name": "lixpoyfz_in_cei", "weight": 0.05, "direction": "maximize", "description": "CEI膜中LixPOyFz含量"},
    {"name": "li2co3_in_cei", "weight": 0.10, "direction": "minimize", "description": "CEI膜中Li2CO3含量"},
]


def calculate_single_score(rank_position: int, total_count: int, weight: float, direction: str) -> float:
    """
    计算单个维度的分数
    
    Args:
        rank_position: 排名位置（从1开始，1表示最优）
        total_count: 总配方数量
        weight: 该维度的权重
        direction: 优化方向 ("maximize", "minimize", "target_1")
    
    Returns:
        该维度的得分
    """
    if total_count == 0:
        return 0.0
    
    # 计算相对排名 (0-1之间，0表示最好，1表示最差)
    relative_rank = (rank_position - 1) / (total_count - 1) if total_count > 1 else 0.0
    
    # 对于"越接近1越好"的指标（锂离子迁移数），需要特殊处理
    # 这里假设已经根据实际值与1的差距进行了排序
    # relative_rank 越小表示越接近1
    
    # 使用平方公式放大优秀排名的优势
    score = (1 - relative_rank ** 2) * 100 * weight
    
    return score


def rank_formulas(formulas: List[Dict], field: str, direction: str) -> Dict[str, int]:
    """
    对所有配方在某个字段上进行排名
    
    Args:
        formulas: 配方列表
        field: 要排名的字段名
        direction: 排名方向 ("maximize": 值越大排名越靠前, "minimize": 值越小排名越靠前)
    
    Returns:
        字典，key为配方ID，value为排名位置（从1开始）
    """
    # 过滤出有该字段数据的配方
    valid_formulas = [f for f in formulas if f.get(field) is not None]
    
    # 根据方向排序
    reverse = (direction == "maximize")
    sorted_formulas = sorted(valid_formulas, key=lambda x: x[field], reverse=reverse)
    
    # 生成排名字典
    rankings = {}
    for rank, formula in enumerate(sorted_formulas, start=1):
        rankings[formula["id"]] = rank
    
    return rankings


def calculate_formula_score(formula: Dict, all_formulas: List[Dict]) -> Dict:
    """
    计算单个配方的总分和各维度分数
    
    Args:
        formula: 当前配方数据
        all_formulas: 所有配方数据列表
    
    Returns:
        包含总分和各维度分数的字典
    """
    total_score = 0.0
    dimension_scores = {}
    total_count = len(all_formulas)
    
    # 对每个评分维度进行计算
    for dimension in SCORING_DIMENSIONS:
        field_name = dimension["name"]
        weight = dimension["weight"]
        direction = dimension["direction"]
        
        # 检查该配方是否有此字段的数据
        if formula.get(field_name) is None:
            # 没有数据，按中间排名计算（75分 * 权重）
            dim_score = (1 - 0.5 ** 2) * 100 * weight
            has_data = False
        else:
            # 有数据，进行排名并计算分数
            rankings = rank_formulas(all_formulas, field_name, direction)
            rank_position = rankings.get(formula["id"], (total_count + 1) // 2)
            dim_score = calculate_single_score(rank_position, total_count, weight, direction)
            has_data = True
        
        dimension_scores[field_name] = {
            "score": round(dim_score, 4),
            "weight": weight,
            "has_data": has_data,
            "value": formula.get(field_name),
            "rank": rankings.get(formula["id"]) if has_data else None
        }
        
        total_score += dim_score
    
    return {
        "formula_id": formula["id"],
        "total_score": round(total_score, 4),
        "dimension_scores": dimension_scores
    }


def score_all_formulas(formulas: List[Dict]) -> List[Dict]:
    """
    对所有配方进行评分
    
    Args:
        formulas: 配方数据列表，每个配方必须包含"id"字段和评分维度字段
    
    Returns:
        包含所有配方评分结果的列表，按总分降序排列
    """
    if not formulas:
        return []
    
    # 为每个配方添加ID（如果没有的话）
    for idx, formula in enumerate(formulas):
        if "id" not in formula:
            formula["id"] = f"formula_{idx+1}"
    
    # 计算每个配方的分数
    scored_results = []
    for formula in formulas:
        result = calculate_formula_score(formula, formulas)
        scored_results.append(result)
    
    # 按总分降序排序
    scored_results.sort(key=lambda x: x["total_score"], reverse=True)
    
    # 添加总体排名
    for rank, result in enumerate(scored_results, start=1):
        result["overall_rank"] = rank
    
    return scored_results


def generate_scoring_report(scored_results: List[Dict]) -> str:
    """
    生成评分报告文本
    
    Args:
        scored_results: 评分结果列表
    
    Returns:
        格式化的评分报告字符串
    """
    report_lines = []
    report_lines.append("=" * 80)
    report_lines.append("配方评分报告")
    report_lines.append("=" * 80)
    report_lines.append(f"\n总计配方数量: {len(scored_results)}\n")
    
    # 打印表头
    report_lines.append(f"{'排名':<6} {'配方ID':<12} {'总分':<10} {'HOMO':<10} {'LUMO':<10} {'能隙':<10} {'电导率':<10}")
    report_lines.append("-" * 80)
    
    # 打印每个配方的评分
    for result in scored_results:
        formula_id = result["formula_id"]
        total_score = result["total_score"]
        overall_rank = result["overall_rank"]
        
        dims = result["dimension_scores"]
        homo_score = dims["homo"]["score"]
        lumo_score = dims["lumo"]["score"]
        gap_score = dims["gap"]["score"]
        conductivity_score = dims["ionic_conductivity"]["score"]
        
        report_lines.append(
            f"{overall_rank:<6} {formula_id:<12} {total_score:<10.2f} "
            f"{homo_score:<10.2f} {lumo_score:<10.2f} {gap_score:<10.2f} "
            f"{conductivity_score:<10.2f}"
        )
    
    report_lines.append("=" * 80)
    
    return "\n".join(report_lines)


if __name__ == "__main__":
    # 测试示例
    test_formulas = [
        {"id": "F001", "homo": -5.2, "lumo": 1.8, "gap": 7.0, "ionic_conductivity": 1e-3, 
         "li_migration_number": 0.9, "lif_in_cei": 0.3, "lixpoyfz_in_cei": 0.2, "li2co3_in_cei": 0.1},
        {"id": "F002", "homo": -5.5, "lumo": 2.0, "gap": 7.5, "ionic_conductivity": 1.5e-3, 
         "li_migration_number": 0.95, "lif_in_cei": 0.35, "lixpoyfz_in_cei": 0.25, "li2co3_in_cei": 0.08},
        {"id": "F003", "homo": -5.0, "lumo": 1.5, "gap": 6.5, "ionic_conductivity": 0.8e-3, 
         "li_migration_number": 0.85, "lif_in_cei": 0.25, "lixpoyfz_in_cei": 0.15, "li2co3_in_cei": 0.15},
    ]
    
    results = score_all_formulas(test_formulas)
    report = generate_scoring_report(results)
    print(report)
    
    # 打印详细信息
    print("\n详细评分信息：")
    for result in results:
        print(f"\n{result['formula_id']} (排名第{result['overall_rank']}):")
        print(f"  总分: {result['total_score']:.2f}")
        for dim_name, dim_info in result["dimension_scores"].items():
            print(f"  {dim_name}: 分数={dim_info['score']:.2f}, 有数据={dim_info['has_data']}, 排名={dim_info['rank']}")
