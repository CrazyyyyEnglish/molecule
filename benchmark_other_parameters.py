import json
from typing import List, Dict, Union
from agent_other import agent_other
from utils.pdf import upload_file_to_tos, pdf_presign
from other_parameters import battery_other_parameters_formatter


formulations ={
"pdf_id":"S058", "formulation_list": [
    {
      "formulation_name": "Baseline-EC-DEC",
      "base_components": [
        {
          "abbreviation_name": "LiPF6",
          "full_name": "Lithium hexafluorophosphate",
          "iupac_name": "lithium;hexafluorophosphate",
          "smiles_name": "[Li+].F[P-](F)(F)(F)(F)F",
          "molecule_type": "SALT",
          "value": 1.0,
          "component_type": "MOLARITY"
        },
        {
          "abbreviation_name": "EC",
          "full_name": "Ethylene carbonate",
          "iupac_name": " 1,3-dioxolan-2-one",
          "smiles_name": "C1COC(=O)O1",
          "molecule_type": "SOLVENT",
          "value": 1.0,
          "component_type": "VOLUME_RATIO"
        },
        {
          "abbreviation_name": "DEC",
          "full_name": "Diethyl carbonate",
          "iupac_name": "2-carboxyoxyethyl hydrogen carbonate;diethyl carbonate;dipropyl carbonate",
          "smiles_name": "CCCOC(=O)OCCC.CCOC(=O)OCC.C(COC(=O)O)OC(=O)O",
          "molecule_type": "SOLVENT",
          "value": 1.0,
          "component_type": "VOLUME_RATIO"
        }
      ],
      "additives": [],
      "description": "Baseline electrolyte used for performance comparison.",
      "recommend": False
    },
    {
      "formulation_name": "Advanced-Trisalt",
      "base_components": [
        {
          "abbreviation_name": "LiTFSI",
          "full_name": "Lithium bis((trifluoromethyl)sulfonyl)azanide",
          "iupac_name": "lithium;bis(trifluoromethylsulfonyl)azanide",
          "smiles_name": "[Li+].C(F)(F)(F)S(=O)(=O)[N-]S(=O)(=O)C(F)(F)F",
          "molecule_type": "SALT",
          "value": 3.0,
          "component_type": "MOLALITY"
        },
        {
          "abbreviation_name": "LiPF6",
          "full_name": "Lithium hexafluorophosphate",
          "iupac_name": "lithium;hexafluorophosphate",
          "smiles_name": "[Li+].F[P-](F)(F)(F)(F)F",
          "molecule_type": "SALT",
          "value": 0.05,
          "component_type": "MOLALITY"
        },
        {
          "abbreviation_name": "FEC",
          "full_name": "Fluoroethylene carbonate",
          "iupac_name": "1,3-dioxol-2-one;4-fluoro-1,3-dioxolan-2-one",
          "smiles_name": "C1C(OC(=O)O1)F.C1=COC(=O)O1",
          "molecule_type": "SOLVENT",
          "value": 1.0,
          "component_type": "VOLUME_RATIO"
        },
        {
          "abbreviation_name": "DMC",
          "full_name": "Dimethyl carbonate",
          "iupac_name": "1-carboxyoxypropan-2-yl hydrogen carbonate;dimethyl carbonate",
          "smiles_name": "CC(COC(=O)O)OC(=O)O.COC(=O)OC",
          "molecule_type": "SOLVENT",
          "value": 4.0,
          "component_type": "VOLUME_RATIO"
        }
      ],
      "additives": [],
      "description": "Recommended: engineered to solve dendrite growth and safety issues; experimental data confirm superior cycling and thermal stability.",
      "recommend": True
    }
  ]
}


final_output, messages,final_output_check= agent_other(f"""
Now you must not work about electrolyte formula anymore,please Help extract information and develop the other parameters list for lithium metal batteries assembled with the given electrolyte by read PDF from given link
 # ! Attention !Core Rule: 1.The formulation name has been given in advance and The use of relevant tools to search for information about the electrolyte is prohibited
                           2. The parameters of the battery corresponding to the recommended electrolyte formula is the focus of the search and they for sure has been showed in PDF , please find them and list.
                           3.THE STEPS:
                           -step1,extract as much as possible batteries about  {json.dumps(formulations, indent=2)} the PDF mentioned,not just the correspond to recommended ones.
                           -step2,According to whether the corresponding electrolyte formula is recommended to sort the batteries, the recommended ones take priority
                           -step3,use PDF extract tool to list regarding information，search for information on one battery at a time.
                           -step4,when entering data, check whether it correctly corresponds to the battery name and electrolyte formula
                          This is a complete process. I need you to ensure that one battery corresponds to a complete thinking and search process（step3 and step4）
                           3. when the data(loading,C-rate,temperature,extreme_temperature,impressed_pressure and test results) is missing,just output as None or 0.0.
                           4. if the data is clear,it must have the corresponding unit rather than "UNKNOWN"
## Key Notes: 1 Forbidden to scan or analyze any electrolyte formula (composition, proportion, structure, etc.). Just use the {json.dumps(formulations, indent=2)}
              2. Extract only the "battery-grade information" using lithium batteries from the PDF and organize it into a list as required.
- PDF link : {pdf_presign("navigator/pdf/S000.pdf/S000.pdf")}
- For each battery, the information includes:
  - The corresponding formulation name
  - Battery name,node material// cathode material kind of cell(coin or pouch)
  - Assembly type (coin/pouch; note if inferred)
  - Cathode, anode, separator materials (include abbreviations and full names)
  - Cathode active material areal loading (original units)
  - electrolyte_loading
  - Test conditions: C-rate (The ratio of the current used to charge or discharge a battery to its rated capacity, usually expressed as a multiple of C), and temperature (The temperature at which the battery is tested,If not mentioned, it is defaulted to 25）,extreme temperature and the impressed pressure.
  - Test results: initial CE, cycle number, CE, decay rate, initial capacity, capacity retention,energy density
  - Source (section/page number)
- The output of the battery information shall follow the order in which they appear in the article and be marked with their respective sources and be a list.
- Present each battery as a distinct section. List each attribute on its own line. Mark recommendations if specified in the PDF.
""".strip())

print('>> Final Output of LLM:\n')
all_content = '\n'.join(final_output)
otherparameters = battery_other_parameters_formatter(all_content)
print('>> All Content:\n', all_content)
print('>> Other Parameters:\n', otherparameters)

# ground_truth = [
#   {
#       "corresponding_formulation": "1 M LiFSI/FDMB (Recommended)",
#       "battery_name": "Li|Cu coin Cell",
#       "assembly_type": "coin",
#       "cathode_material": "Li",
#       "Cathode_active_material_areal_loading_value": None,
#       "Cathode_active_material_areal_loading_unit": "UNKNOWN",
#       "anode_material": "Cu",
#       "separator_material": "Celgard 2325",
#       "electrolyte_loading_value": None,
#       "electrolyte_loading_unit": "UNKNOWN",
#       "test_conditions": {
#         "c_rate_value": None,
#         "c_rate_unit": "C",
#         "temperature_value": 25.0,
#         "temperature_unit": "degree centigrade",
#         "extreme_temperature_value": None,
#         "extreme_temperature_unit": "degree centigrade",
#         "extreme_temperature_battery_performance": "None",
#         "impressed_pressure_value": None,
#         "impressed_pressure_unit": "UNKNOWN"
#       },
#       "test_results": [
#         {
#           "initial_CE_value": 97.6,
#           "initial_CE_unit": "%",
#           "cycle_number": 300,
#           "CE_value": 99.3,
#           "CE_unit": "%",
#           "coulombic_efficiency_decay_rate_value": None,
#           "coulombic_efficiency_decay_rate_unit": "%/cycle",
#           "initial_capacity_value": None,
#           "initial_capacity_unit": "UNKNOWN",
#           "capacity_retention_value": None,
#           "capacity_retention_unit": "%",
#           "energy_density_value": None,
#           "energy_density_unit": "UNKNOWN"
#         }
#       ]
#     },
#     {
#       "corresponding_formulation": "1 M LiFSI/FDMB (Recommended)",
#       "battery_name": "Li|NMC532 coin Cell",
#       "assembly_type": "coin",
#       "cathode_material": "NMC532",
#       "Cathode_active_material_areal_loading_value":10,
#       "Cathode_active_material_areal_loading_unit": "mAh/cm2",
#       "anode_material": "Li",
#       "separator_material": "Celgard 2325",
#       "electrolyte_loading_value": None,
#       "electrolyte_loading_unit": "UNKNOWN",
#       "test_conditions": {
#         "c_rate_value": 0.33,
#         "c_rate_unit": "C",
#         "temperature_value": 25.0,
#         "temperature_unit": "degree centigrade",
#         "extreme_temperature_value": 40.0,
#         "extreme_temperature_unit": "degree centigrade",
#         "extreme_temperature_battery_performance": "Survived temperature fluctuations",
#         "impressed_pressure_value": None,
#         "impressed_pressure_unit": "UNKNOWN"
#       },
#       "test_results": [
#         {
#           "initial_CE_value": None,
#           "initial_CE_unit": "%",
#           "cycle_number": 420,
#           "CE_value": 99.98,
#           "CE_unit": "%",
#           "coulombic_efficiency_decay_rate_value": None,
#           "coulombic_efficiency_decay_rate_unit": "%/cycle",
#           "initial_capacity_value": None,
#           "initial_capacity_unit": "UNKNOWN",
#           "capacity_retention_value": 90.0,
#           "capacity_retention_unit": "%",
#           "energy_density_value": None,
#           "energy_density_unit": "UNKNOWN"
#         }
#       ]
#     },
#     {
#       "corresponding_formulation": "1 M LiFSI/FDMB (Recommended)",
#       "battery_name": "Li|NMC532 coin Cell",
#       "assembly_type": "coin",
#       "cathode_material": "NMC532",
#       "Cathode_active_material_areal_loading_value": None,
#       "Cathode_active_material_areal_loading_unit": "UNKNOWN",
#       "anode_material": "Li",
#       "separator_material": "Celgard 2325",
#       "electrolyte_loading_value": 6.0,
#       "electrolyte_loading_unit": "g/Ah",
#       "test_conditions": {
#         "c_rate_value": 0.33,
#         "c_rate_unit": "C",
#         "temperature_value": 25.0,
#         "temperature_unit": "degree centigrade",
#         "extreme_temperature_value": None,
#         "extreme_temperature_unit": "degree centigrade",
#         "extreme_temperature_battery_performance": "None",
#         "impressed_pressure_value": None,
#         "impressed_pressure_unit": "UNKNOWN"
#       },
#       "test_results": [
#         {
#           "initial_CE_value": None,
#           "initial_CE_unit": "%",
#           "cycle_number": 210,
#           "CE_value": None,
#           "CE_unit": "%",
#           "coulombic_efficiency_decay_rate_value": None,
#           "coulombic_efficiency_decay_rate_unit": "%/cycle",
#           "initial_capacity_value": None,
#           "initial_capacity_unit": "UNKNOWN",
#           "capacity_retention_value": None,
#           "capacity_retention_unit": "%",
#           "energy_density_value": None,
#           "energy_density_unit": "UNKNOWN"
#         }
#       ]
#     },
#     {
#       "corresponding_formulation": "1 M LiFSI/FDMB (Recommended)",
#       "battery_name": "Cu|NMC532 pouch Cell",
#       "assembly_type": "pouch",
#       "cathode_material": "NMC532",
#       "Cathode_active_material_areal_loading_value": 3.5,
#       "Cathode_active_material_areal_loading_unit": "mAh/cm2",
#       "anode_material": "Cu",
#       "separator_material": "None",
#       "electrolyte_loading_value": 2.0,
#       "electrolyte_loading_unit": "g/Ah",
#       "test_conditions": {
#         "c_rate_value": 0.3,
#         "c_rate_unit": "C",
#         "temperature_value": None,
#         "temperature_unit": "degree centigrade",
#         "extreme_temperature_value": None,
#         "extreme_temperature_unit": "degree centigrade",
#         "extreme_temperature_battery_performance": "None",
#         "impressed_pressure_value": 250.0,
#         "impressed_pressure_unit": "kPa"
#       },
#       "test_results": [
#         {
#           "initial_CE_value": None,
#           "initial_CE_unit": "%",
#           "cycle_number": 100,
#           "CE_value": None,
#           "CE_unit": "%",
#           "coulombic_efficiency_decay_rate_value": None,
#           "coulombic_efficiency_decay_rate_unit": "%/cycle",
#           "initial_capacity_value": None,
#           "initial_capacity_unit": "UNKNOWN",
#           "capacity_retention_value": 80.0,
#           "capacity_retention_unit": "%",
#           "energy_density_value": 325.0,
#           "energy_density_unit": "Wh/kg"
#         }
#       ]
#     },
#     {
#       "corresponding_formulation": "1 M LiFSI/FDMB (Recommended)",
#       "battery_name": "Cu|NMC811 pouch Cell",
#       "assembly_type": "pouch",
#       "cathode_material": "NMC811",
#       "Cathode_active_material_areal_loading_value": 3.5,
#       "Cathode_active_material_areal_loading_unit": "mAh/cm2",
#       "anode_material": "Cu",
#       "separator_material": "None",
#       "electrolyte_loading_value":2.0,
#       "electrolyte_loading_unit": "g/Ah",
#       "test_conditions": {
#         "c_rate_value": 0.3,
#         "c_rate_unit": "C",
#         "temperature_value": 25.0,
#         "temperature_unit": "degree centigrade",
#         "extreme_temperature_value": None,
#         "extreme_temperature_unit": "degree centigrade",
#         "extreme_temperature_battery_performance": "None",
#         "impressed_pressure_value": 250.0,
#         "impressed_pressure_unit": "kPa"
#       },
#       "test_results": [
#         {
#           "initial_CE_value": None,
#           "initial_CE_unit": "%",
#           "cycle_number": 70,
#           "CE_value": None,
#           "CE_unit": "%",
#           "coulombic_efficiency_decay_rate_value": None,
#           "coulombic_efficiency_decay_rate_unit": "%/cycle",
#           "initial_capacity_value": None,
#           "initial_capacity_unit": "UNKNOWN",
#           "capacity_retention_value": None,
#           "capacity_retention_unit": "%",
#           "energy_density_value": None,
#           "energy_density_unit": "UNKNOWN"
#         }
#       ]
#     }
#   ]


# def score_lithium_battery_results(
#     generated_json: str,  
#     ground_truth_list: List[Dict]  
# ) -> Dict:

#     # 定义可打分字段和单个电池满分 
#     scoreable_fields = [
#         ("Cathode_active_material_areal_loading_value", None),
#         ("electrolyte_loading_value", None),
#         ("test_conditions", "c_rate_value"),
#         ("test_conditions", "temperature_value"),
#         ("test_conditions", "extreme_temperature_value"),
#         ("test_conditions", "impressed_pressure_value"),
#         ("test_results[0]", "initial_CE_value"),
#         ("test_results[0]", "cycle_number"),
#         ("test_results[0]", "CE_value"),
#         ("test_results[0]", "coulombic_efficiency_decay_rate_value"),
#         ("test_results[0]", "initial_capacity_value"),
#         ("test_results[0]", "capacity_retention_value"),
#         ("test_results[0]", "energy_density_value")
#     ]
#     single_battery_full_score = len(scoreable_fields)  # 13分
#     generated_data = json.loads(generated_json)
#     generated_list = generated_data.get("otherparameterslist", [])


#    # 为每个电池生成“唯一性标识” （阴极➕电池类型）
#     def get_battery_identifier(battery: Dict) -> str:
#         assembly_type = battery.get("assembly_type", "unknown_type")
#         cathode_material = battery.get("cathode_material", "unknown_cathode")
#         return f"{assembly_type}_{cathode_material}".lower()  # 统一小写

#     # 构建参考电池的“标识→电池”映射（便于快速匹配）
#     gt_identifier_map = {}
#     for gt_battery in ground_truth_list:
#         identifier = get_battery_identifier(gt_battery)
#         gt_identifier_map[identifier] = gt_battery  # 一个标识对应一个参考电池


#     # 步骤3：分3类处理生成电池（关键优化：精准匹配+过滤多余电池）
#     detailed_records = []
#     total_earned = 0
#     matched_battery_count = 0
#     used_gt_identifiers = set()  # 记录已匹配的参考电池标识，避免重复匹配

#     # 3.1 先处理“能匹配到参考电池”的生成电池
#     for gen_battery in generated_list:
#         gen_identifier = get_battery_identifier(gen_battery)
#         gen_name = gen_battery.get("battery_name")

#         # 检查该生成电池是否在参考电池中存在
#         if gen_identifier in gt_identifier_map and gen_identifier not in used_gt_identifiers:
#             gt_battery = gt_identifier_map[gen_identifier]
#             gt_name = gt_battery.get("battery_name")
#             used_gt_identifiers.add(gen_identifier)

#             # 字段比对（逻辑不变，复用原代码）
#             battery_earned = 0
#             field_records = []
#             for (parent_key, child_key) in scoreable_fields:
#                 # 提取生成结果值
#                 if parent_key == "test_results[0]":
#                     gen_test_results = gen_battery.get("test_results", [])
#                     gen_value = gen_test_results[0].get(child_key) if (len(gen_test_results) > 0 and isinstance(gen_test_results[0], Dict)) else None
#                 else:
#                     gen_value = gen_battery.get(parent_key) if child_key is None else gen_battery.get(parent_key, {}).get(child_key)

#                 # 提取参考值
#                 if parent_key == "test_results[0]":
#                     gt_test_results = gt_battery.get("test_results", [])
#                     gt_value = gt_test_results[0].get(child_key) if (len(gt_test_results) > 0 and isinstance(gt_test_results[0], Dict)) else None
#                 else:
#                     gt_value = gt_battery.get(parent_key) if child_key is None else gt_battery.get(parent_key, {}).get(child_key)

#                 # 归一化和匹配判断
#                 def normalize(v):
#                     if v in (None, "None", "null"):
#                         return None
#                     try:
#                         return round(float(v), 6)
#                     except:
#                         return None
#                 norm_gen = normalize(gen_value)
#                 norm_gt = normalize(gt_value)
#                 is_match = norm_gen == norm_gt

#                 # 记录字段结果
#                 field_name = f"{parent_key}.{child_key}" if child_key else parent_key
#                 field_records.append({
#                     "字段名": field_name,
#                     "生成值": gen_value,
#                     "参考值": gt_value,
#                     "是否匹配": is_match,
#                     "得分": 1 if is_match else 0
#                 })
#                 battery_earned += 1 if is_match else 0

#             # 记录匹配结果
#             matched_battery_count += 1
#             total_earned += battery_earned
#             detailed_records.append({
#                 "生成电池名称": gen_name,
#                 "参考电池名称": gt_name,
#                 "状态": "成功比对（精准匹配）",
#                 "单电池得分": battery_earned,
#                 "单电池满分": single_battery_full_score,
#                 "字段比对详情": field_records
#             })

#         # 3.2 处理“参考电池中不存在”的生成电池（如Li//Cu）
#         elif gen_identifier not in gt_identifier_map:
#             detailed_records.append({
#                 "生成电池名称": gen_name,
#                 "参考电池名称": "无对应参考电池（非目标电池）",
#                 "状态": "未比对（生成电池为多余类型）",
#                 "单电池得分": 0,
#                 "单电池满分": single_battery_full_score
#             })

#         # 3.3 处理“参考电池已被其他生成电池匹配”的情况（避免重复匹配）
#         else:
#             detailed_records.append({
#                 "生成电池名称": gen_name,
#                 "参考电池名称": gt_identifier_map[gen_identifier].get("battery_name"),
#                 "状态": "未比对（参考电池已被其他生成电池匹配）",
#                 "单电池得分": 0,
#                 "单电池满分": single_battery_full_score
#             })


#     # 步骤4：处理“参考电池未被任何生成电池匹配”的情况（如参考电池缺失）
#     for gt_identifier, gt_battery in gt_identifier_map.items():
#         if gt_identifier not in used_gt_identifiers:
#             gt_name = gt_battery.get("battery_name", "未命名参考电池")
#             detailed_records.append({
#                 "比对索引": len(detailed_records) + 1,
#                 "生成电池名称": "无对应生成电池",
#                 "参考电池名称": gt_name,
#                 "状态": "未比对（生成电池缺失）",
#                 "单电池得分": 0,
#                 "单电池满分": single_battery_full_score
#             })


#     # 步骤5：计算总分（不变，但总分满分=参考电池总数×单电池满分）
#     total_full_score = single_battery_full_score * len(ground_truth_list)
#     percentage_score = (total_earned / total_full_score) * 100 if total_full_score > 0 else 0.0


#     # 返回结果（不变）
#     return {
#         "基础信息": {
#             "匹配到的电池数量": matched_battery_count,
#             "生成电池总数": len(generated_list),
#             "参考电池总数": len(ground_truth_list),
#             "单个电池满分": single_battery_full_score,
#             "总分满分": total_full_score,
#             "实际总得分": total_earned
#         },
#         "百分制分数": round(percentage_score, 2),
#         "详细比对记录": detailed_records
#     }

# scoring_result = score_lithium_battery_results(
#     generated_json=otherparameters,  
#     ground_truth_list=ground_truth   
# )

# print("\n" + "="*50)
# print("【最终打分结果】")
# print("="*50)
# print("1. 基础评分信息：")
# basic_info = scoring_result["基础信息"]
# for key, value in basic_info.items():
#     print(f"   - {key}: {value}")
# print(f"\n2. 百分制分数：{scoring_result['百分制分数']}分")

# print("\n3. 详细比对记录：")
# for record in scoring_result["详细比对记录"]:
#     print(f"   - 生成电池：{record['生成电池名称']}")
#     print(f"   - 参考电池：{record['参考电池名称']}")
#     print(f"   - 状态：{record['状态']}")
#     print(f"   - 单电池得分：{record['单电池得分']}/{record['单电池满分']}")