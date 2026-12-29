"""
测试 fang_agent 模块是否可以正常导入
"""

import sys
from pathlib import Path

# 添加父目录到路径以便导入
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

try:
    print("测试1: 导入 fang_agent 模块...")
    from fang_agent import score_all_formulas, generate_scoring_report, SCORING_DIMENSIONS
    print("✓ 成功导入模块")
    
    print("\n测试2: 检查评分维度配置...")
    print(f"找到 {len(SCORING_DIMENSIONS)} 个评分维度:")
    for dim in SCORING_DIMENSIONS:
        print(f"  - {dim['name']}: 权重={dim['weight']}, 方向={dim['direction']}")
    
    print("\n测试3: 运行简单评分测试...")
    test_formulas = [
        {"id": "F001", "homo": -5.2, "lumo": 1.8, "gap": 7.0, 
         "ionic_conductivity": 1e-3, "li_migration_number": 0.9, 
         "lif_in_cei": 0.3, "lixpoyfz_in_cei": 0.2, "li2co3_in_cei": 0.1},
        {"id": "F002", "homo": -5.5, "lumo": 2.0, "gap": 7.5, 
         "ionic_conductivity": 1.5e-3, "li_migration_number": 0.95, 
         "lif_in_cei": 0.35, "lixpoyfz_in_cei": 0.25, "li2co3_in_cei": 0.08},
    ]
    
    results = score_all_formulas(test_formulas)
    print(f"✓ 成功评分 {len(results)} 个配方")
    
    print("\n评分结果:")
    for result in results:
        print(f"  {result['formula_id']}: 总分={result['total_score']:.2f}, 排名={result['overall_rank']}")
    
    print("\n✅ 所有测试通过！fang_agent 模块工作正常。")
    
except Exception as e:
    print(f"\n❌ 测试失败: {str(e)}")
    import traceback
    traceback.print_exc()
