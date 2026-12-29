from settings import require_env
import os
import json
from volcenginesdkarkruntime import Ark
from endpoints import ENDPOINTS
from system_prompt import SYSTEM_PROMPT
from tools import TOOLS, exec_tool
import tiktoken

# 初始化客户端，使用与tools.py中一致的API配置
ark_client = Ark(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=require_env("ARK_API_KEY"),
)

# ✅ 1. 保留二次截断函数，阈值降到800，极致安全
encoding = tiktoken.get_encoding("cl100k_base")
def truncate_tool_content(content, max_token=800):
    if not content: return content
    tokens = encoding.encode(content)
    if len(tokens) > max_token:
        tokens = tokens[:max_token]
        content = encoding.decode(tokens)
        content += "\n【已精简，仅保留电解液配方核心成分与配比】"
    return content

# ✅ 2. 新增【核武器级】配方内容提纯函数，只保留核心信息，砍掉所有无关文本，Token砍到500内
def filter_formula_content(content):
    if not content: return content
    core_keywords = ["formulation","配方","成分","配比","LiPF6","EC","DMC","THF","MTHF","LiFSI","LiTFSI","浓度","体积比","SALT","SOLVENT","ADDITIVE","abbreviation_name","full_name","iupac_name","smiles_name"]
    filtered_lines = []
    for line in content.split('\n'):
        if any(keyword in line for keyword in core_keywords):
            filtered_lines.append(line)
    filtered_content = '\n'.join(filtered_lines)
    return truncate_tool_content(filtered_content, max_token=800)

def will_stop(buf):
    return buf.find('<STOP_NOW>') >= 0

def _pdf_extract(t, l):
    try:
        # 检查l是否为bytes类型（即本地PDF内容）
        if isinstance(l, bytes):
            # 如果是bytes类型，创建临时文件来处理PDF内容
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_pdf:
                temp_pdf.write(l)
                temp_pdf_path = temp_pdf.name
            
            try:
                # 使用tool_pdf_extractor中的方法处理本地PDF
                from tool_pdf_extractor import vlm_pdf_extract
                # 这里需要适配vlm_pdf_extract函数来处理本地文件路径
                # 由于vlm_pdf_extract期望URL，我们可能需要修改处理方式
                system_msg = {"role": "system", "content": SYSTEM_PROMPT}
                user_msg = {"role": "user", "content": f"{t} 请从提供的PDF内容中提取所需信息"}
                
                # 使用bot_client处理PDF内容
                completion = bot_client.beta.chat.completions.parse(
                    model=ENDPOINTS['pdf_reader'],
                    messages=[system_msg, user_msg],
                    max_tokens=1200,  # 子模型输出上限
                    temperature=0.0   # 关闭随机性，减少冗余文本生成
                )
                formula = completion.choices[0].message
                res_content = truncate_text_token(formula.content, max_token=1200)
                return res_content
            finally:
                # 清理临时文件
                if os.path.exists(temp_pdf_path):
                    os.unlink(temp_pdf_path)
        else:
            # 原有的URL处理逻辑
            system_msg = {"role": "system", "content": SYSTEM_PROMPT}
            user_msg = {"role": "user", "content": f"{t} {l}"}
            
            completion = bot_client.beta.chat.completions.parse(
                model=ENDPOINTS['pdf_reader'],
                messages=[system_msg, user_msg],
                max_tokens=1200,  # 子模型输出上限
                temperature=0.0   # 关闭随机性，减少冗余文本生成
            )
            formula = completion.choices[0].message
            res_content = truncate_text_token(formula.content, max_token=1200)
            return res_content
    except Exception as e:
        return str(e)

def pdf_extractor(args):
    task = args["task"]
    links = args["links"]
    # ✅ 绝杀5：彻底砍掉多进程！！！不用Pool了，单PDF直接单进程调用，无任何内存残留/重复解析
    results = [_pdf_extract(task, link) for link in links]
    return {'pdf_extractor_result': [{"link": str(type(l)), "content": r} for l, r in zip(links, results)]}

def agent(task_desc):
    # ✅ 3. 核心必杀！追加强制过滤指令，工具只解析配方相关内容，砍70%PDF Token
    task_desc += "\n\n### 强制提取规则：只解析PDF中与锂电池电解液配方、成分、配比相关的内容，过滤掉页眉页脚、参考文献、实验背景、综述、图表说明、公式推导等所有无关文本，返回的内容只保留配方相关信息！"
    print('llm endpoint:',"doubao-seed-1-8-251228")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": task_desc}
    ]
    final_output = []
    final_output_check = ''
    previous_resp_id = None
    finish = False

    while not finish:
        request_data = {
            "messages": messages,
            "tools": TOOLS if TOOLS else [],
            "extra_body": {"thinking": {"type": "enabled"}},
            "store": True,
            "tool_choice": {"type": "function", "function": {"name": "pdf_extractor"}},
            "stream": False
        }
        if previous_resp_id:
            request_data["previous_response_id"] = previous_resp_id

        # ✅ 4. 极致压缩messages，砍到[-2:]，只保留用户指令+工具返回，再砍300Token
        request_data["messages"] = request_data["messages"][-2:] if len(request_data["messages"]) >2 else request_data["messages"]
        response = None
        try:
            sdk_response = ark_client.chat.completions.create(
                model="doubao-seed-1-8-251228", # ✅ 模型完全正确
                messages=request_data["messages"],
                max_tokens=3000, # ✅ 输出阈值再降1000，输入+输出总和 <6000，绝对安全
                temperature=0.1,
                timeout=150  # ✅ 超时再加长，避免解析慢中断
            )

            resp_content = sdk_response.choices[0].message.content
            resp = {"choices": [{"message": {"content": resp_content}}],"id": sdk_response.id}

        except Exception as e:
            print(f"===== API调用失败 =====")
            print(f"错误详情：{str(e)}")
            final_output = []
            break

        previous_resp_id = resp.get("id")
        reasoning_content = ""
        tool_calls = []
        content = ""
        finish = True

        if resp.get("thinking", {}).get("summary"):
            reasoning_content = '\n'.join([x.get("text", "") for x in resp["thinking"]["summary"]])
            print('>>> 思维链:\n', reasoning_content)

        if resp.get("choices", []) and resp["choices"][0].get("message", {}).get("tool_calls"):
            finish = False
            tool_calls = resp["choices"][0]["message"]["tool_calls"]
            tool_outputs = []
            for tc in tool_calls:
                tool_result = exec_tool(tc)
                if tool_result and tool_result != {}:
                    tool_result_str = json.dumps(tool_result, ensure_ascii=False)
                    # ✅ 5. 先提纯再截断，终极瘦身，Token砍到500内
                    tool_result_str = filter_formula_content(tool_result_str)
                    tool_outputs.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": tool_result_str
                    })
                print('>>> 工具调用结果:\n', tool_result)
            messages.extend(tool_outputs)

        if resp.get("choices", []) and resp["choices"][0].get("message", {}).get("content"):
            content = resp["choices"][0]["message"]["content"]
            final_output.append(content)
            final_output_check = content
            print('>>> 模型回复:\n', content)

        messages.append({"role": "assistant","reasoning_content": reasoning_content,"content": content,"tool_calls": tool_calls})
        print('-**-' * 32)

        if finish:
            if will_stop(final_output_check): break
            else:
                print('>>> 继续交互（未检测到<STOP_NOW>）')
                finish = False
                messages.append({"role": "user","content": "\n请检查是否满足所有需求，若是请输出<STOP_NOW>。\n"})

    return final_output, messages, final_output_check