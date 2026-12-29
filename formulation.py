from settings import require_env
import json
from typing import List, Optional
from enum import Enum
import os  # 新增：用于环境变量读取（可选）

# 1. 导入火山方舟SDK（删除requests）
from volcenginesdkarkruntime import Ark
from pydantic import BaseModel, Field, TypeAdapter, ValidationError
from endpoints import ENDPOINTS  # 复用模型映射字典
from component_library import common_component_library

# -------------------------- 1. 保留原有枚举和模型定义（无错误） --------------------------
class MoleculeType(str, Enum):
    """分子类型枚举：溶剂、盐（溶质）、添加剂或基础溶液"""
    SOLVENT = "SOLVENT"  # 溶剂
    SALT = "SALT"        # 盐（溶质）
    ADDITIVE = "ADDITIVE"  # 添加剂
    BASE_SOLUTION = "BASE_SOLUTION"  # 基础溶液
    POLYMER_MATRIX = "POLYMER_MATRIX"  # 聚合物基质（新增）

class ComponentType(str, Enum):
    """比例类型枚举"""
    VOLUME_RATIO = "VOLUME_RATIO"  # 体积比，仅适用于溶剂
    MASS_PERCENT = "MASS_PERCENT"  # 质量百分比（新类型，总和为100%）
    MOLAR_RATIO = "MOLAR_RATIO"    # 摩尔比，适用于溶剂和盐
    VOLUME = "VOLUME"              # 体积，仅适用于溶剂,单位ml
    WEIGHT_RATIO = "WEIGHT_RATIO"  #重量比
    GRAM = "GRAM"                  #重量 单位g
    MOLARITY = "MOLARITY"          # 摩尔浓度(mol/L)，仅适用于盐
    MOLALITY = "MOLALITY"          # 质量摩尔浓度(mol/kg)，仅适用于盐
    ADDITIVE_GRAM = "ADDITIVE_GRAM"#添加剂重量 单位g
    ADDITIVE_PPM = "ADDITIVE_PPM"  # ppm浓度，mg/kg，仅适用于添加剂
    ADDITIVE_MASS_RATIO = "ADDITIVE_MASS_RATIO" #添加剂质量百分比（后加入时单独考虑）
    ADDITIVE_VOLUME_RATIO = "ADDITIVE_VOLUME_RATIO" #添加剂体积百分比（后加入时单独考虑）
    ADDITIVE_COATING_MASS_PER_AREA = "ADDITIVE_COATING_MASS_PER_AREA"  # 涂层负载量，单位mg/cm²，仅适用于涂层
    UNKNOWN_RATIO = "UNKNOWN_RATIO"  # 未知比例

class ConstituentMolecule(BaseModel):
    """组成分子模型，描述电解液中的一种成分"""
    abbreviation_name: Optional[str] = None  # 缩写名称
    full_name: str                           # 全名
    iupac_name: Optional[str] = None         # IUPAC名称
    smiles_name: Optional[str] = None        # SMILES表达式
    molecule_type: MoleculeType              # 分子类型：溶剂、盐或添加剂
    value: float                             # 占比数值
    component_type: ComponentType            # 比例类型

class Formulation(BaseModel):
    """配方模型，描述一个完整的电解液配方"""
    formulation_name: str = Field(description="Name of the electrolyte formulation")
    base_components: List[ConstituentMolecule] = Field(default_factory=list, description="Basic components including solvents/salts/polymer_matrix (sum to 100%)")
    additives: List[ConstituentMolecule] = Field(default_factory=list, description="Additives (percentage of total mass/volume or certain value)")
    description: str                        # 配方描述
    recommend: bool                         # 是否推荐该配方

class FormulationList(BaseModel):
    """配方列表模型，包含多个电解液配方"""
    formulation_list: List[Formulation]     # 配方列表

# -------------------------- 2. 修复核心函数（删除requests，适配Ark SDK） --------------------------
def molecule_formulation_formatter(content):
    """
    将原始文本解析为结构化的电解液配方数据（FormulationList）
    :param content: 包含配方信息的原始文本
    :return: 符合FormulationList模型的JSON字符串（带缩进）
    """
    # 1. 初始化火山方舟SDK客户端（复用测试成功的配置）
    client = Ark(
        base_url="https://ark.cn-beijing.volces.com/api/v3",  # SDK测试成功的base_url（v3）
        api_key=require_env("ARK_API_KEY"),      # 你的有效API Key
        # api_key=os.getenv("ARK_API_KEY")  # 推荐：从环境变量读取，更安全
    )

    # 2. 构造提示词（保留原有业务规则，仅优化格式）
    system_prompt = f"""Please convert the content into given format with the following rules:
    1. First, extract the name of the electrolyte formulation.
    2. Second, analyze basic electrolyte components (solvents , salts or base_solution)
    3. Third, extract the smiles_name and full name and iupac_name of each component,using {common_component_library} to check the answer.
    4. For each component in the formulation,extract data with original numbers ，then judge what the component_type is.
    5. Additives are represented as percentage of total mass OR percentage of total volume (including base components) or certain value.
       - For example, 2% means 2% of the total mass OR 2% of the total volume
    6.When the solvent is just one kind,the value should be 100.0 and the component_type should be VOLUME_RATIO，but if not,use the original data(for example:1:1,take 1 as volume ratio) from PDF.
    7. When the ratio is unclear, output ComponentType as UNKNOWN_RATIO and output value as None.
    8. Keep base components and additives separate in the output
    9. check whether you have take all the formulations and justify the wrong answer.
    10. Output in pure English with numbers as Arabic numerals. No non-English characters, Unicode, subscripts/superscripts, or special symbols.
    11.When there are appended numbers, convert them to normal numbers
    12.!!!Before output, you should check and correct the content as following rules:
        - After output, check against the description to see if there are any missing ingredients, especially additives!
        - After all the content is generated, check whether the unknown data is correctly output with null instead of being represented by 1.0 or negative numbers!
        - When the base_component and additive are both empty list of all formulations,just output empty "formulation_list" and explain the article doesnot meet the requirement.
    # FORMAT REQUIREMENT: Output only the JSON string of FormulationList model, no extra text.
    """

    # 3. 使用Ark SDK调用大模型（核心：删除所有requests逻辑）
    try:
        # SDK调用（复用测试成功的方式）
        sdk_response = client.chat.completions.create(
            model=ENDPOINTS['seed1.6_250615'],  # 复用ENDPOINTS，避免硬编码
            messages=[
                {"role": "system", "content": system_prompt},  # 系统提示词
                {"role": "user", "content": content}           # 用户输入（原始文本）
            ],
            max_tokens=16384,
            temperature=0.2,
            timeout=120  # 适配PDF解析长任务
        )

        # 提取大模型返回的JSON字符串
        raw_json = sdk_response.choices[0].message.content.strip()

    except Exception as e:
        print(f"调用火山方舟失败：{e}")
        # 失败时返回空的FormulationList（简化Pydantic序列化）
        empty_formulas = FormulationList(formulation_list=[])
        return empty_formulas.model_dump_json(indent=2, ensure_ascii=False)

    # 4. 解析并验证结构化数据
    try:
        # 验证并解析为FormulationList实例
        formulas = FormulationList.model_validate_json(raw_json)
    except (KeyError, ValidationError, json.JSONDecodeError) as e:
        print(f"解析配方数据失败：{e}，原始返回：{raw_json}")
        # 解析失败时返回空列表
        formulas = FormulationList(formulation_list=[])

    # 5. 序列化返回（简化TypeAdapter，直接用model_dump_json）
    return formulas.model_dump_json(indent=2, ensure_ascii=False)