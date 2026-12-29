from settings import require_env
import json
from typing import List, Optional, Union
from enum import Enum
import os
from volcenginesdkarkruntime import Ark

from pydantic import BaseModel, Field, TypeAdapter, validator, ValidationError
from endpoints import ENDPOINTS
from component_library import common_component_library  # 若未使用可注释


# -------------------------- 1. 修复枚举类（保持不变，补充注释） --------------------------
class AssemblyType(str, Enum):
    """电池的组装类型"""
    COIN = "coin"
    POUCH = "pouch"


class capacity_unit(str, Enum):
    """电池的容量单位"""
    mAh_g = "mAh/g"
    mAh = "mAh"
    Ah = "Ah"
    mAh_cm2 = "mAh/cm2"
    UNKNOWN = "UNKNOWN"


class Cathode_active_material_unit(str, Enum):
    """电池的阴极活跃材料单位"""
    mg_cm2 = "mg/cm2"
    mAh_cm2 = "mAh/cm2"
    UNKNOWN = "UNKNOWN"


class energy_density(str, Enum):
    """电池的能量密度单位"""
    Wh_g = "Wh/g"
    Wh_kg = "Wh/kg"
    UNKNOWN = "UNKNOWN"


class electrolyte_loading(str, Enum):
    """电池的注液量单位"""
    mg = "mg"
    μL = "μL"
    g_Ah = "g/Ah"
    mg_mAh = "mg/mAh"
    UNKNOWN = "UNKNOWN"


class pressure_unit(str, Enum):
    """电池的压力单位"""
    kPa = "kPa"
    Pa = "Pa"
    Mpa = "MPa"
    UNKNOWN = "UNKNOWN"


# -------------------------- 2. 修复TestConditions（补全验证器逻辑） --------------------------
class TestConditions(BaseModel):
    """电池的测试条件（拆分数值与单位）"""
    # C-rate 拆分
    c_rate_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the C-rate (without unit), e.g., 1, 0.5"
    )
    c_rate_unit: str = "C"

    # 温度拆分
    temperature_value: Union[float, None] = Field(
        default=25.0,
        description="Numerical value of the test temperature (without unit), e.g., 25, 45"
    )
    temperature_unit: str = "degree centigrade"

    extreme_temperature_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the extreme temperature (not room temperature), e.g., -10, 80"
    )
    extreme_temperature_unit: str = "degree centigrade"
    extreme_temperature_battery_performance: Optional[str] = Field(
        default=None,
        description="The battery performance at the extreme temperature"
    )

    impressed_pressure_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the impressed pressure (without unit), e.g., 100, 200"
    )
    impressed_pressure_unit: pressure_unit = Field(default=pressure_unit.UNKNOWN)


# -------------------------- 3. 修复CE_after_cycle（改为字段，而非类） --------------------------
class TestResults(BaseModel):
    """电池的测试结果（拆分数值与单位，循环圈数保持单一数值）"""
    initial_CE_value: Union[float, None] = Field(
        default=None,
        description="The coulomb efficiency of the first lap，Carefully determine if it exists!"
    )
    initial_CE_unit: str = "%"

    cycle_number: Union[int, None] = Field(
        default=None,
        description="The cycle number of the battery test (integer, no unit), e.g., 500"
    )

    CE_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the average Coulombic Efficiency (without unit), e.g., 99.85"
    )
    CE_unit: str = "%"

    # 修复：移除动态变量引用，明确计算公式逻辑
    coulombic_efficiency_decay_rate_value: Union[float, None] = Field(
        default=None,
        description="Calculated by: (average CE - CE after cycle) / cycle number (output only numerical value)"
    )
    coulombic_efficiency_decay_rate_unit: str = "%/cycle"

    # 新增：CE_after_cycle作为字段（而非类）
    CE_after_cycle_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the Coulombic Efficiency after the cycle (without unit), e.g., 99.85"
    )

    initial_capacity_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the initial capacity (without unit), e.g., 175.0"
    )
    initial_capacity_unit: capacity_unit = Field(default=capacity_unit.UNKNOWN)

    capacity_retention_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the capacity retention (without unit), e.g., 85.20"
    )
    capacity_retention_unit: str = "%"

    energy_density_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the energy density the cell show"
    )
    energy_density_unit: energy_density = Field(default=energy_density.UNKNOWN)



# -------------------------- 4. 修复Basic_Battery_Information（补全默认值） --------------------------
class Basic_Battery_Information(BaseModel):
    # 组装类型
    assembly_type: AssemblyType = Field(default=AssemblyType.COIN)  # 补全默认值
    # 电池的阴极材料
    cathode_material: str = Field(
        default="UNKNOWN",
        description="The cathode material of the battery, such as NCM811,LiFePO4"
    )
    # 电池的阴极材料面载量
    Cathode_active_material_areal_loading_value: Union[float, None] = Field(
        default=None,
        description="The areal loading value of the cathode active material"
    )
    # 电池的阴极活跃材料单位
    Cathode_active_material_areal_loading_unit: Cathode_active_material_unit = Field(
        default=Cathode_active_material_unit.UNKNOWN)
    # 电池的阳极材料
    anode_material: str = Field(default="UNKNOWN", description="The anode material of the battery, such as Cu")
    # 电池的隔膜材料
    separator_material: str = Field(default="UNKNOWN", description="The separator material of the battery")
    # 电池的注液量
    electrolyte_loading_value: Union[float, None] = Field(
        default=None,
        description="Numerical value of the electrolyte loading per cell "
    )
    electrolyte_loading_unit: electrolyte_loading = Field(default=electrolyte_loading.UNKNOWN)



# -------------------------- 5. 修复OtherParameters/OtherParametersList --------------------------
class OtherParameters(BaseModel):
    """其他指标的输出模型，描述除了电解液配方外的其他指标"""
    corresponding_formulation: str = Field(
        default="UNKNOWN",
        description="The formulation name the battery correspond to , such as '1.0 M LiPF6/EC-DMC'"
    )
    battery_name: str = Field(
        default="UNKNOWN",
        description=f"The name of the battery,form :[cathode_material]//[anode_material] kind of cell(coin or pouch), such as SiMP//NCA coin cell"
    )
    basic_battery_information: Basic_Battery_Information = Field(default_factory=Basic_Battery_Information)
    test_conditions: TestConditions = Field(default_factory=TestConditions)
    test_results: List[TestResults] = Field(default_factory=list)


class OtherParametersList(BaseModel):
    """其他指标的输出模型列表,包含多个OtherParameters"""
    otherparameterslist: List[OtherParameters] = Field(default_factory=list)


# -------------------------- 6. 核心函数：适配火山方舟，修复调用逻辑 --------------------------
def battery_other_parameters_formatter(content):
    """
    将 agent 提取的原始电池指标内容，按 OtherParametersList 模型格式化为结构化 JSON
    :param content: agent 返回的原始文本（包含电池组装类型、正负极材料、测试条件、性能结果等）
    :return: 符合 OtherParametersList 模型的 JSON 字符串（带缩进）
    """
    # 初始化火山方舟SDK客户端（复用测试成功的配置）
    client = Ark(
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        api_key=require_env("ARK_API_KEY"),
    )

    # 修复提示词：明确枚举值格式、参数变化规则
    system_prompt = f"""Please convert the content into the JSON format of OtherParametersList model with the following strict rules:
    1. For each battery:
       - Extract `corresponding_formulation` (electrolyte formulation name) and `battery_name` (format: [cathode]//[anode] coin/pouch cell).
       - If any test parameter (C-rate/temperature/pressure) changes for the same battery, list it as a new entry in `otherparameterslist`.
    2. For all numerical fields:
       - If missing, output null (NOT 0/0.0/1.0/negative numbers).
       - For units: use enum values (e.g., "mAh/g" for capacity_unit, "kPa" for pressure_unit; unknown unit = "UNKNOWN").
    3. Data validation rules:
       - Ensure `test_results` is a list (even if only one set of results).
       - Verify `coulombic_efficiency_decay_rate_value` is calculated as (CE_value - CE_after_cycle_value) / cycle_number (if data exists).
       - All text must be pure English (no non-English chars/subscripts/special symbols).
    4. Output ONLY the JSON string of OtherParametersList (no extra text, comments, or explanations).
    5. Final check:
       - Confirm all unknown data is marked as null, units are correct for each field.
       - Ensure each battery's parameters match its `battery_name` and `test_conditions`.
    """

    # 核心修复：使用SDK调用（替代requests）
    try:
        # SDK调用大模型（复用测试成功的逻辑）
        sdk_response = client.chat.completions.create(
            model=ENDPOINTS['seed1.6_250615'],  # 复用ENDPOINTS，避免硬编码
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content}
            ],
            max_tokens=16384,
            temperature=0.2,
            timeout=120
        )
        # 提取大模型返回的JSON字符串
        raw_json = sdk_response.choices[0].message.content.strip()
    except Exception as e:
        print(f"火山方舟API调用失败：{e}")
        # 失败时返回空模型（修复：model_dump_json直接返回str，无需decode）
        empty_result = OtherParametersList(otherparameterslist=[])
        return empty_result.model_dump_json(indent=2, ensure_ascii=False)

    # 解析大模型返回的JSON字符串
    try:
        # 验证并解析为OtherParametersList实例
        otherparameters = OtherParametersList.model_validate_json(raw_json)
    except (KeyError, ValidationError, json.JSONDecodeError) as e:
        print(f"解析结构化数据失败：{e}，原始返回：{raw_json}")
        otherparameters = OtherParametersList(otherparameterslist=[])

    # 修复Pydantic 2.x的序列化（直接返回model_dump_json结果）
    return otherparameters.model_dump_json(indent=2, ensure_ascii=False)