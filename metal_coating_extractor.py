from settings import require_env
import os
import json
from config import get_local_pdf_by_number


def extract_text_from_pdf(pdf_content):
    """
    从PDF二进制内容中提取文本（使用PyMuPDF）
    """
    try:
        import fitz  # PyMuPDF
        
        # 将二进制内容转换为PDF文档
        doc = fitz.open(stream=pdf_content, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        
        return text
    except ImportError:
        print("警告：未安装PyMuPDF (fitz)，请运行 'pip install PyMuPDF' 来支持PDF文本提取")
        return None
    except Exception as e:
        print(f"PDF读取失败：{str(e)}")
        return None


def analyze_pdf_for_battery_info(pdf_number):
    """
    分析特定编号的PDF文件的电池信息
    """
    print(f"正在分析PDF文件编号: S{pdf_number}")
    
    try:
        # 使用config.py中的函数获取PDF内容
        pdf_content = get_local_pdf_by_number(pdf_number)
        
        # 提取PDF文本
        pdf_text = extract_text_from_pdf(pdf_content)
        if not pdf_text:
            print(f"无法从PDF中提取文本: S{pdf_number}.pdf")
            return None, None
        
        # 限制文本长度以适应API限制
        max_text_length = 100000  # 根据API限制调整
        if len(pdf_text) > max_text_length:
            print(f"文本长度超过限制，截取前{max_text_length}字符")
            pdf_text = pdf_text[:max_text_length]
        
        # 初始化Ark客户端（不设置代理）
        from volcenginesdkarkruntime import Ark
        client = Ark(
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            api_key=require_env("ARK_API_KEY"),
        )

        # 准备提示词
        prompt = f"""
        请仔细分析以下PDF文本内容，并提取其中与电池相关的信息：

        {pdf_text}

        请提取以下信息（如果存在）：
        1. 电池类型和组成
        2. 电极材料（阳极、阴极）
        3. 电解质组成
        4. 电池性能参数（如容量、循环寿命、效率等）
        5. 金属涂层相关信息（如果存在）
        6. 实验条件和测试方法
        7. 任何与电池性能改进相关的关键发现

        请以结构化JSON格式返回提取的信息，包含以下字段：
        - battery_type: 电池类型
        - anode_material: 阳极材料
        - cathode_material: 阴极材料
        - electrolyte: 电解质
        - performance_params: 性能参数
        - metal_coating_info: 金属涂层信息
        - key_findings: 关键发现
        """

        try:
            # 调用大模型API
            response = client.chat.completions.create(
                model="doubao-seed-1-8-251228",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.2,
                max_tokens=4000
            )

            # 提取结果
            result = response.choices[0].message.content
            
            # 记录token使用情况
            usage = response.usage if hasattr(response, 'usage') else None
            if usage:
                print(f"Token使用情况 - 输入: {usage.prompt_tokens}, 输出: {usage.completion_tokens}, 总计: {usage.total_tokens}")
                token_info = {
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens
                }
            else:
                print("未能获取token使用情况")
                token_info = {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            
            print(f"成功分析PDF: S{pdf_number}.pdf")
            # 返回结果和token信息
            return result, token_info

        except Exception as e:
            print(f"API调用失败：{str(e)}")
            return None, None
            
    except FileNotFoundError as e:
        print(f"PDF文件不存在: S{pdf_number}.pdf")
        return None, None
    except Exception as e:
        print(f"处理PDF文件时出错: {str(e)}")
        return None, None


def main():
    """
    主函数：分析特定编号的PDF文件并提取电池信息
    """
    print("金属涂层电池信息提取器")
    print("此程序将分析特定编号的PDF文件并提取电池相关信息")
    
    # 获取用户输入的PDF编号
    pdf_number = input("请输入要分析的PDF编号（例如：124，对应S124.pdf）: ").strip()
    
    try:
        pdf_number = int(pdf_number)
    except ValueError:
        print("错误：请输入有效的数字编号")
        return
    
    print(f"\n开始分析 S{pdf_number}.pdf ...")
    
    result, token_info = analyze_pdf_for_battery_info(pdf_number)
    
    if result:
        # 生成输出文件名
        output_file = f"metal_coating_analysis_S{pdf_number}.json"
        
        # 尝试解析结果为JSON以格式化输出
        try:
            parsed_result = json.loads(result)
            print("\n提取的电池信息:")
            print(json.dumps(parsed_result, ensure_ascii=False, indent=2))
        except json.JSONDecodeError:
            print("\nAPI返回结果:")
            print(result)
        
        # 保存结果到文件，包括token信息
        output_data = {}
        try:
            output_data = json.loads(result)
        except json.JSONDecodeError:
            output_data = {"result": result}
        
        # 添加token使用信息到输出数据
        output_data['token_usage'] = token_info
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n分析完成！结果已保存到 {output_file}")
        
        if token_info:
            print(f"Token使用统计 - 输入: {token_info['prompt_tokens']}, 输出: {token_info['completion_tokens']}, 总计: {token_info['total_tokens']}")
    else:
        print(f"\n分析失败！")


if __name__ == "__main__":
    main()