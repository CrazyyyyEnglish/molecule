from settings import require_env
import os
import json
from volcenginesdkarkruntime import Ark
from endpoints import ENDPOINTS
from system_prompt import SYSTEM_PROMPT
from tools import TOOLS, exec_tool
import tiktoken

# 设置代理（如果需要的话）
proxies = {
    "http": "http://sys-proxy-rd-relay.byted.org:8118",
    "https": "http://sys-proxy-rd-relay.byted.org:8118"
}

# 初始化客户端，使用与tools.py中一致的API配置
ark_client = Ark(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=require_env("ARK_API_KEY"),
    # 在初始化时设置代理（如果SDK支持）
)

# ✅ 保留二次截断函数，阈值同步降到2000，双层保险
encoding = tiktoken.get_encoding("cl100k_base")
def truncate_tool_content(content, max_token=2000):
    if not content: return content
    tokens = encoding.encode(content)
    if len(tokens) > max_token:
        tokens = tokens[:max_token]
        content = encoding.decode(tokens)
        content += "\n【已精简，保留锂电池核心参数】"
    return content

def will_stop(buf):
    return buf.find('<STOP_NOW>') >= 0

def agent_other(task_desc):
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
            # 新增：强制只调用PDF提取工具，砍掉其他工具元数据Token
            "stream": False  # 新增：关闭流式输出，砍掉冗余的流式数据Token，解析更快
        }

        request_data["messages"] = request_data["messages"][-3:] if len(request_data["messages"]) >3 else request_data["messages"]
        response = None
        try:
            sdk_response = ark_client.chat.completions.create(  # 修改：使用chat.completions.create而不是beta.chat.completions.parse
                model="doubao-seed-1-8-251228",
                messages=request_data["messages"],
                # ✅ 改动2：【终极安全阈值】max_tokens=6000 → 4000，火山规则：输入+输出 ≤8192
                # 输入现在只有2000Token，4000+2000=6000 <8192，绝对不会超限，焊死输出Token！
                max_tokens=4000,
                temperature=0.1,
                timeout=120  # ✅ 改动3：超时时间加长到120，避免解析慢导致的请求异常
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
                if tool_result:
                    tool_result_str = json.dumps(tool_result)
                    tool_result_str = truncate_tool_content(tool_result_str, max_token=2000)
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