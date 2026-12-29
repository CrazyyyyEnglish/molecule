from settings import require_env
"""
配方PDF解析与评分工作流
从data_fang文件夹读取PDF文件 → 调用API提取关键信息 → 使用打分函数评分 → 输出JSON结果
"""

import os
import json
import time
import re
from pathlib import Path
from datetime import datetime
from volcenginesdkarkruntime import Ark

from scoring import score_all_formulas, generate_scoring_report




# API配置
API_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
API_KEY = require_env("ARK_API_KEY")
MODEL_NAME = "doubao-seed-1-8-251228"

# 文件夹配置
PROJECT_ROOT = Path(__file__).parent.parent  # parent.parent: fang_agent的父目录 = 项目根目录
DATA_DIR = PROJECT_ROOT / "data_fang"
OUTPUT_DIR = PROJECT_ROOT / "data_fang_output"

# 日志配置
LOG_FILE = OUTPUT_DIR / f"workflow_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

# ==================== PDF文件选择配置（重要！）====================
# 选项1: 使用 None 表示处理所有PDF文件
# 选项2: 指定具体文件编号列表，例如 ["F001", "F003", "F005"] 只处理这3个文件
# 选项3: 指定单个文件编号，例如 "F001" 只处理这一个文件
SELECTED_FILES = "F001"  # ← 修改这里来选择需要处理的PDF文件
# 示例: SELECTED_FILES = ["F001", "F002"]  # 只处理F001和F002
# 示例: SELECTED_FILES = "F001"  # 只处理F001



EXTRACTION_PROMPT = """请分析这个PDF文件，提取其中配方的关键参数信息。

需要提取的字段如下（数值类型）：
1. homo: HOMO值（最高占据分子轨道能量，单位：eV）
2. lumo: LUMO值（最低未占据分子轨道能量，单位：eV）
3. gap: HOMO-LUMO能隙（单位：eV）
4. ionic_conductivity: 离子电导率（单位：S/cm，可能是科学计数法如1e-3）
5. li_migration_number: 锂离子迁移数（范围0-1，越接近1越好）
6. lif_in_cei: CEI膜中LiF的含量（比例，如0.3表示30%）
7. lixpoyfz_in_cei: CEI膜中LixPOyFz的含量（比例）
8. li2co3_in_cei: CEI膜中Li2CO3的含量（比例）

注意：
- 如果某个字段在PDF中没有找到，请设置为 null
- 确保提取的数值准确，包括正负号
- 如果是科学计数法，请保持原样（如 1.5e-3）
- 只提取数值，不要包含单位

请以JSON格式输出，格式如下：
{
    "homo": -5.2,
    "lumo": 1.8,
    "gap": 7.0,
    "ionic_conductivity": 1.0e-3,
    "li_migration_number": 0.9,
    "lif_in_cei": 0.3,
    "lixpoyfz_in_cei": 0.2,
    "li2co3_in_cei": 0.1
}

如果PDF中包含多个配方，请提取最完整或最主要的那个配方。
"""



def setup_directories():
    if not DATA_DIR.exists():
        raise FileNotFoundError(f"数据文件夹不存在: {DATA_DIR}")
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✓ 输出目录已就绪: {OUTPUT_DIR}")


def get_pdf_files(selected_files=None):
    """
    获取PDF文件列表
    
    Args:
        selected_files: 可选，指定要处理的文件编号
                       - None: 处理所有PDF文件
                       - 字符串: 处理单个文件，如 "F001"
                       - 列表: 处理多个文件，如 ["F001", "F003", "F005"]
    
    Returns:
        PDF文件路径列表
    """
    all_pdf_files = sorted([f for f in DATA_DIR.iterdir() if f.suffix.lower() == '.pdf'])
    
    if not all_pdf_files:
        return []
    
    # 如果没有指定文件，返回所有PDF
    if selected_files is None:
        print(f"📋 模式: 处理所有PDF文件 ({len(all_pdf_files)} 个)")
        return all_pdf_files
    
    # 如果指定的是字符串，转换为列表
    if isinstance(selected_files, str):
        selected_files = [selected_files]
    
    # 根据指定的编号过滤文件
    selected_paths = []
    for pdf_file in all_pdf_files:
        if pdf_file.stem in selected_files:  # stem 是文件名不含扩展名的部分，如 "F001"
            selected_paths.append(pdf_file)
    
    # 检查是否有未找到的文件
    found_ids = [p.stem for p in selected_paths]
    missing_ids = [fid for fid in selected_files if fid not in found_ids]
    
    if missing_ids:
        print(f"⚠️  警告: 以下文件未找到: {missing_ids}")
    
    print(f"📋 模式: 处理指定的 {len(selected_paths)} 个PDF文件")
    print(f"   文件列表: {[p.stem for p in selected_paths]}")
    
    return selected_paths


def extract_info_from_pdf(pdf_path: str) -> dict:
    try:
        # 读取PDF文件内容
        with open(pdf_path, 'rb') as f:
            pdf_content = f.read()
        
        print(f"正在读取PDF: {pdf_path.name}")
        
        # 初始化Ark客户端
        client = Ark(
            base_url=API_BASE_URL,
            api_key=API_KEY,
        )
        
        # 将PDF内容转换为base64编码（如果需要）
        # 注意：根据API文档调整此处，可能需要先上传到TOS或使用其他方式
        # 这里假设可以直接传递文件路径或需要先处理
        
        # 调用大模型API
        print(f" 正在调用API提取信息...")
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": EXTRACTION_PROMPT},
                        {
                            "type": "file_url",
                            "file_url": {
                                "url": str(pdf_path.absolute())  # 传递本地文件路径
                            }
                        }
                    ]
                }
            ],
            temperature=0.3,  # 降低温度以提高提取准确性
            max_tokens=2048
        )
        
        # 提取响应内容
        result_text = response.choices[0].message.content.strip()
        
        # 尝试解析JSON
        try:
            # 查找JSON部分（可能包含额外的解释文本）
            json_match = re.search(r'\{[\s\S]*\}', result_text)
            if json_match:
                json_str = json_match.group(0)
                extracted_data = json.loads(json_str)
            else:
                extracted_data = json.loads(result_text)
            
            print(f"  ✓ 成功提取数据")
            
            # 记录token使用情况
            usage = response.usage
            print(f" Token使用: prompt={usage.prompt_tokens}, completion={usage.completion_tokens}, total={usage.total_tokens}")
            
            return {
                "success": True,
                "data": extracted_data,
                "raw_response": result_text,
                "token_usage": {
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens
                }
            }
            
        except json.JSONDecodeError as e:
            print(f"  ⚠️  JSON解析失败: {e}")
            return {
                "success": False,
                "error": f"JSON解析失败: {str(e)}",
                "raw_response": result_text
            }
    
    except Exception as e:
        print(f"  ✗ API调用失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


def process_single_pdf(pdf_path: Path) -> dict:
    formula_id = pdf_path.stem  # 例如 "F001"
    
    print(f"\n{'='*60}")
    print(f"处理文件: {pdf_path.name} (ID: {formula_id})")
    print(f"{'='*60}")
    
    # 调用API提取信息
    result = extract_info_from_pdf(pdf_path)
    
    if result["success"]:
        formula_data = result["data"]
        formula_data["id"] = formula_id
        
        return {
            "formula_id": formula_id,
            "status": "success",
            "data": formula_data,
            "token_usage": result.get("token_usage", {})
        }
    else:
        error_msg = result.get("error", "未知错误")
        print(f"  ❌ 处理失败: {error_msg}")
        
        return {
            "formula_id": formula_id,
            "status": "failed",
            "error": error_msg,
            "data": None
        }


def save_results(formulas: list, scored_results: list, output_path: Path):
    """
    保存结果到JSON文件
    
    Args:
        formulas: 原始配方数据列表
        scored_results: 评分结果列表
        output_path: 输出文件路径
    """
    output_data = {
        "metadata": {
            "total_formulas": len(formulas),
            "successful_extractions": sum(1 for f in formulas if f["status"] == "success"),
            "failed_extractions": sum(1 for f in formulas if f["status"] == "failed"),
            "processing_time": datetime.now().isoformat(),
            "scoring_dimensions": [
                {"name": dim["name"], "weight": dim["weight"], "description": dim["description"]}
                for dim in __import__('scoring', fromlist=['SCORING_DIMENSIONS']).SCORING_DIMENSIONS
            ]
        },
        "formulas": formulas,
        "scored_results": scored_results
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n✓ 结果已保存到: {output_path}")


def write_log(message: str):
    """写入日志文件"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {message}\n"
    
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_line)


# ==================== 主工作流 ====================

def main():
    """主工作流函数"""
    print("=" * 80)
    print("配方PDF解析与评分工作流")
    print("=" * 80)
    
    try:
        # 1. 初始化
        setup_directories()
        write_log("工作流开始执行")
        
        # 2. 获取PDF文件列表（使用配置的选择）
        pdf_files = get_pdf_files(SELECTED_FILES)
        if not pdf_files:
            print("❌ 未找到PDF文件")
            write_log("未找到PDF文件")
            return
        
        print(f"\n📁 找到 {len(pdf_files)} 个PDF文件")
        write_log(f"找到 {len(pdf_files)} 个PDF文件")
        
        # 3. 逐个处理PDF文件
        all_formulas = []
        failed_files = []
        
        for idx, pdf_path in enumerate(pdf_files, start=1):
            print(f"\n进度: [{idx}/{len(pdf_files)}]")
            write_log(f"开始处理文件 {idx}/{len(pdf_files)}: {pdf_path.name}")
            
            result = process_single_pdf(pdf_path)
            all_formulas.append(result)
            
            if result["status"] == "failed":
                failed_files.append({
                    "file": pdf_path.name,
                    "error": result["error"]
                })
                write_log(f"处理失败: {pdf_path.name} - {result['error']}")
            else:
                write_log(f"处理成功: {pdf_path.name}")
            
            # 添加延迟避免API限流
            if idx < len(pdf_files):
                time.sleep(2)
        
        # 4. 过滤出成功的配方用于评分
        successful_formulas = [f["data"] for f in all_formulas if f["status"] == "success" and f["data"]]
        
        if not successful_formulas:
            print("\n❌ 没有成功提取的配方，无法进行评分")
            write_log("没有成功提取的配方")
            return
        
        print(f"\n\n{'='*80}")
        print(f"✅ 成功提取 {len(successful_formulas)} 个配方，开始评分...")
        print(f"{'='*80}")
        
        # 5. 进行评分
        scored_results = score_all_formulas(successful_formulas)
        
        # 6. 生成并打印评分报告
        report = generate_scoring_report(scored_results)
        print("\n" + report)
        write_log("评分完成")
        
        # 7. 保存结果
        output_file = OUTPUT_DIR / f"formulas_scored_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        save_results(all_formulas, scored_results, output_file)
        
        # 8. 打印统计信息
        print(f"\n{'='*80}")
        print("📊 处理统计")
        print(f"{'='*80}")
        print(f"总文件数: {len(pdf_files)}")
        print(f"成功提取: {len(successful_formulas)}")
        print(f"提取失败: {len(failed_files)}")
        
        if failed_files:
            print(f"\n❌ 失败的文件列表:")
            for fail in failed_files:
                print(f"  - {fail['file']}: {fail['error']}")
        
        # 计算总token消耗
        total_tokens = sum(
            f.get("token_usage", {}).get("total_tokens", 0) 
            for f in all_formulas 
            if f["status"] == "success"
        )
        print(f"\n💰 总Token消耗: {total_tokens}")
        
        write_log(f"工作流完成 - 成功:{len(successful_formulas)}, 失败:{len(failed_files)}, 总Token:{total_tokens}")
        
        print(f"\n✓ 工作流执行完成！")
        print(f"详细日志: {LOG_FILE}")
        
    except Exception as e:
        error_msg = f"工作流执行失败: {str(e)}"
        print(f"\n❌ {error_msg}")
        write_log(error_msg)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
