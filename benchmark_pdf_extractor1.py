import json

from agent import agent
from formulation import molecule_formulation_formatter
from component_library import common_component_library
from config import PDF_LINK1



final_output, messages,final_output_check = agent(f""""
Help develop an electrolyte formula for lithium metal batteries by read PDF from given link
- PDF link : {PDF_LINK1}
- Show all formulations in the list,not just the recommend one.
- For each electrolyte formula, please return the constituent molecules(with iupac format and SIMILES format) and their proportions,you can use {common_component_library} to check the answer.
- When extract formulation from PDF, please tell the tool to extract as much as possible, not just the recommended ones. But please find out which formulations are recommended.
- The output of the formulations shall follow the order in which they appear in the article and be marked with their respective sources.
- For each component in the formulation,extract data with original numbers ，then judge what the component_type is.
- When the solvent is just one kind,the value should be 100.0 and the component_type should be VOLUME_RATIO，but if not,use the original data(for example:1:1,take 1 as volume ratio) from PDF.
- In PDF, it will have abbreviation name and full name for every molecule, please extract them all.
- If there is tool to convert molecule to SMILES format, please use it.
""".strip())

print('>> Final Output of LLM:\n', final_output)
full_content = '\n'.join(final_output)
formulations = molecule_formulation_formatter(full_content)
print('>> Formulation:\n', formulations)



# ground_truth = [
#     {
#   "pdf_id": "S025",
#   "formulation_list": [
#     {
#       "formulation_name": "1.0 M LiPF6/EC-DMC",
#       "base_components": [
#         {
#           "abbreviation_name": "LiPF6",
#           "full_name": "Lithium hexafluorophosphate",
#           "iupac_name": "lithium hexafluorophosphate",
#           "smiles_name": "[Li+].[F-][P+](F)(F)(F)(F)F",
#           "molecule_type": "SALT",
#           "value": 1.0,
#           "component_type": "MOLARITY"
#         },
#         {
#           "abbreviation_name": "EC",
#           "full_name": "Ethylene carbonate",
#           "iupac_name": "1,3-dioxolan-2-one",
#           "smiles_name": "C1COC(=O)O1",
#           "molecule_type": "SOLVENT",
#           "value": 1,
#           "component_type": "VOLUME_RATIO"
#         },
#         {
#           "abbreviation_name": "DMC",
#           "full_name": "Dimethyl carbonate",
#           "iupac_name": "dimethyl carbonate",
#           "smiles_name": "COC(=O)OCH3",
#           "molecule_type": "SOLVENT",
#           "value": 1,
#           "component_type": "VOLUME_RATIO"
#         }
#       ],
#       "additives": [],
#       "description": "1.0 M lithium hexafluorophosphate (LiPF6) dissolved in a mixture of ethylene carbonate (EC) and dimethyl carbonate (DMC) (solvent ratio not specified; concentration-based formulation). Typical carbonate-based electrolyte for lithium-ion batteries, suitable for baseline performance comparison.",
#       "recommend": False
#     },
#     {
#       "formulation_name": "2.0 M LiPF6 in 1:1 v/v THF/MTHF Electrolyte for Lithium Metal Batteries",
#       "base_components": [
#         {
#           "abbreviation_name": "THF",
#           "full_name": "Tetrahydrofuran",
#           "iupac_name": "oxolane",
#           "smiles_name": "C1CCOC1",
#           "molecule_type": "SOLVENT",
#           "value": 1.0,
#           "component_type": "VOLUME_RATIO"
#         },
#         {
#           "abbreviation_name": "MTHF",
#           "full_name": "2-Methyltetrahydrofuran",
#           "iupac_name": "2-methyloxolane",
#           "smiles_name": "CC1CCCO1",
#           "molecule_type": "SOLVENT",
#           "value": 1.0,
#           "component_type": "VOLUME_RATIO"
#         },
#         {
#           "abbreviation_name": "LiPF6",
#           "full_name": "Lithium hexafluorophosphate",
#           "iupac_name": "lithium hexafluorophosphate",
#           "smiles_name": "[Li+].[F-][P+](F)(F)(F)(F)F",
#           "molecule_type": "SALT",
#           "value": 2.0,
#           "component_type": "MOLARITY"
#         }
#       ],
#       "additives": [],
#       "description": "The key electrolyte formulation for lithium metal batteries (specifically for microsized alloy anodes like Si, Al, Bi) recommended by the authors is: 2.0 M Lithium hexafluorophosphate (LiPF6) in a 1:1 volume/volume (v/v) mixture of Tetrahydrofuran (THF) and 2-Methyltetrahydrofuran (MTHF).",
#       "recommend": True
#     }
#   ]
#     }
# ]

# def norm_str(buf):
#         """标准化字符串，将下标数字转换为普通数字"""
#         subscript_to_normal = str.maketrans('₀₁₂₃₄₅₆₇₈₉', '0123456789')
#         return str(buf).translate(subscript_to_normal).strip()  # 处理空值和空格

# def score_single_component(c1, c2):
#         """计算单个组分的匹配分数"""
#         match_fields = [
#             "full_name", "iupac_name", "abbreviation_name",
#             "smiles_name", "molecule_type", "value", "component_type"
#         ]
        
#         match_count = 0
#         total_fields = len(match_fields)
        
#         for field in match_fields:
#             val1 = c1.get(field, "")
#             val2 = c2.get(field, "")
            
#             if field == "value":
#                 try:
#                     val1 = round(float(val1), 2)
#                     val2 = round(float(val2), 2)
#                 except (ValueError, TypeError):
#                     val1 = str(val1)
#                     val2 = str(val2)

#             # 字符串标准化后比对
#             if norm_str(val1) == norm_str(val2):
#                 match_count += 1
        
#         # 判定分数
#         if match_count == total_fields:
#             return 1.0
#         elif 0 < match_count < 4:
#             return 0.4
#         elif 3 < match_count < total_fields:
#             return 0.8
#         else:
#             return 0.0

# def score_component_list(list_a, list_b):
#         """计算两组分列表的匹配总分"""
        
#         # 按缩写排序（确保顺序不影响匹配）
#         sorted_a = sorted(list_a, key=lambda x: norm_str(x.get("abbreviation_name", "")))
#         sorted_b = sorted(list_b, key=lambda x: norm_str(x.get("abbreviation_name", "")))
        
#         # 逐组分比对计分
#         total = 0.0

#         if list_a == [] and list_b == []:
#             total += 1.0
#         else:
        
#             max_len = max(len(sorted_a), len(sorted_b))
#             for i in range(max_len):
#                 comp_a = sorted_a[i] if i < len(sorted_a) else None
#                 comp_b = sorted_b[i] if i < len(sorted_b) else None
                
#                 if comp_a and comp_b:
#                     total += score_single_component(comp_a, comp_b)
        
#         return total

# def score_recommend_status(fa, fb):
#         rec_a = fa.get("recommend")
#         rec_b = fb.get("recommend") 
#         return 3.0 if rec_a == rec_b else 0.0

# def calculate_formula_score(fa, fb):
#         """计算单个配方的总匹配分"""
#         base_a = fa.get("base_components", [])
#         base_b = fb.get("base_components", [])
        
#         additive_a = fa.get("additives", [])
#         additive_b = fb.get("additives", [])
        
#         base_score = score_component_list(base_a, base_b)
#         additive_score = score_component_list(additive_a, additive_b)
#         rec_score = score_recommend_status(fa, fb)
        
#         return base_score + additive_score + rec_score

# def calculate_full_score(ground_truth):
#         """计算原始理论满分"""
#         total_full = 0.0
#         for gt_item in ground_truth:
#             formulations_in_gt = gt_item.get("formulation_list", [])
#             for fa in formulations_in_gt:
#                 base_count = max(1,len([
#                     c for c in fa.get("base_components", [])      # 统计基础成分数量 空列表时默认1分
#                 ]))
#                 additive_count = max(1,len([
#                     c for c in fa.get("additives", [])             # 统计additives组分数量 空列表时默认1分
#                 ]))
#                 total_full += (base_count + additive_count) * 1.0 + 3.0
#         return total_full

#     # 分数标准化函数 
# def normalize_score(original_actual, original_full, target_full=100.0):
#         if original_full == 0:
#             return 0.0  # 避免除以0，无基准时标准化得分为0
#         normalized_actual = (original_actual / original_full) * target_full
#         return round(normalized_actual, 2)

#     # 解析formulations数据

# formulations_data = json.loads(formulations)
# formulations_list = formulations_data.get("formulation_list", []) 


#     # 1. 计算原始分数
# original_actual_total = 0.0
# original_full_total = calculate_full_score(ground_truth)  # 无基准时为0
    
# if ground_truth and formulations_list:
#         for gt_item in ground_truth:
#             gt_formulations = gt_item.get("formulation_list", [])
#             for fa in gt_formulations:
#                 max_score = 0.0
#                 for fb in formulations_list:
#                     current_score = calculate_formula_score(fa, fb)
#                     if current_score > max_score:
#                         max_score = current_score
#                 original_actual_total += max_score
# elif not ground_truth:
#         print("no ground truth")
# elif not formulations_list:
#         print("no formulations")

#     # 2. 分数标准化（兼容原始满分为0）
# target_full_score = 100.0
# normalized_actual_score = normalize_score(original_actual_total, original_full_total, target_full_score)

#     # 3. 统计配方总数
# gt_total_formulas = sum(len(gt.get("formulation_list", [])) for gt in ground_truth)
# fb_total_formulas = len(formulations_list)

#     # ---------------------- 输出结果（兼容ground_truth为空） ----------------------
# print("\n" + "="*60)
# print("配方比对打分结果（标准化至100分制）")
# print("="*60)
# print(f"ground_truth配方总数: {gt_total_formulas}")
# print(f"formulations配方总数: {fb_total_formulas}")
# print(f"理论满分分数: {target_full_score:.1f} 分")
# print(f"实际总得分: {normalized_actual_score:.1f} 分")
#     # 匹配率仅当原始满分非0时显示，避免0分母
# if original_full_total > 0:
#         print(f"匹配率: {normalized_actual_score:.1f}%")
# else:
#         print(f"匹配率: 无基准数据，无法计算")
# print("-"*60)
# print("原始分数参考（非输出重点）:")
# print(f"  原始理论满分: {original_full_total:.1f} 分")
# print(f"  原始实际得分: {original_actual_total:.1f} 分")
# print("="*60)
