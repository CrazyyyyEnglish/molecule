from settings import require_env
import openai
import json
from typing import List
from urllib.parse import urlparse
from tools import molecule_name_search, pdf_search

base_url="https://search-va.byteintl.net/gpt/openapi/online/v2/crawl/openai/deployments/gpt_openapi"

api_version = "2024-03-01-preview"

# For test
# model_name = "gcp-claude37-sonnet"

ak = require_env("CLAUDE_API_KEY")
model_name = "gcp-claude4.1-opus"
max_tokens = 4095  # range: [1, 4095]
client = openai.AzureOpenAI(
    azure_endpoint=base_url,
    api_version=api_version,
    api_key=ak,
)

def get_filename_from_url(url):
    parsed_url = urlparse(url)
    path = parsed_url.path
    filename = path.split('/')[-1]
    return filename

def encode_image_to_base64(image_path):
    import base64
    image_path = './data/tmp/' + get_filename_from_url(image_path)
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def pdf_parser(task: str, path: str):
    try:
        resp = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": [
                    {"type": "text", "text": task},
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": encode_image_to_base64(path)
                        }
                    }
                ]}
            ],
            max_tokens=max_tokens,
        )

        return resp.choices[0].message.content
    except Exception as e:
        return 'PDF parser failed'


TOOLS = [{
    "type": "function",
    "function": {
        "name": "pdf_search",
        "description": "PDF search",
        "parameters": {
            "type": "object",
            "properties": {
                "queries": {
                    "type": "array",  #
                    "items": {
                        "type": "string"  # 数组元素为字符串类型
                    },
                    "description": "Provide diverse queries to search related PDF documents and download/upload them to some place"
                },
            },
            "required": [
                "queries"
            ]
        }
    }
}, {
    "type": "function",
    "function": {
        "name": "molecule_name_search",
        "description": "Given molecule names in iupac format, and search possible names in inchikey and SIMILES format for each molecule",
        "parameters": {
            "type": "object",
            "properties": {
                "names": {
                    "type": "array",  #
                    "items": {
                        "type": "string"  # 数组元素为字符串类型
                    },
                    "description": "content about molecule formulation."
                },
            },
            "required": [
                "names"
            ]
        }
    }
},{
    "type": "function",
    "function": {
        "name": "pdf_parser",
        "description": "Extract key informations by parsing PDF according to user task",
        "parameters": {
            "type": "object",
            "properties": {
                "task": {
                    "type": "string",
                    "description": "describe what kind of information need to be extract from PDF"
                },
                "path": {
                    "type": "string",
                    "description": "Local path of PDF file"
                },
            },
            "required": [
                "task", "path"
            ]
        }
    }
}]

def run():

    messages = []

    system_msg = {'role': 'system', 'content': "You are agent and try to use the tools to solve user's problems. The result should be in JSON format."}


    user_msg = {'role': 'user', 'content': [{
                        "type": "text",
                        "text": '''Please help find as many formulas for the electrolyte of lithium iron phosphate batteries as possible. 
- For each formula, please return the constituent molecules(with iupac format and SIMILES format) and their proportions.
- When extract formulation from each PDF, please tell the tool to extract as much as possible, not just the recommended ones. But please find out which formulations are recommended.
- In PDF, it will have abbreviation name and full name for every molecule, please extract them all.
- You should remove duplicated formulations.
- If there is tool to convert molecule to SMILES format, please use it.
- You can search multiple times after read previous search results.
    '''}]}

    messages = [system_msg, user_msg]


    while True:
        print("-" * 32)
        print(f"messages: {messages[-1]}")

        resp = client.chat.completions.create(
            model = model_name,
            messages = messages,
            tools = TOOLS,
            max_tokens=10240,
        )

        print(f"Output: {resp.choices[0].message.content}")

        # 获取模型响应
        assistant_message = resp.choices[0].message
        messages.append({
            'role': 'assistant', 
            'content': assistant_message.content,
            'tool_calls': assistant_message.tool_calls
        })
        
        # 检查是否有工具调用
        if not assistant_message.tool_calls:
            # 没有工具调用，返回最终结果
            return assistant_message.content
        
        # 处理工具调用
        for tool_call in assistant_message.tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)
            
            print(f">>> tool_name: {tool_name}")
            print(f">>> tool_args: {tool_args}")

            if tool_name == "pdf_search":
                function_result = pdf_search(tool_args)
            elif tool_name == "pdf_parser":
                function_result = pdf_parser(** tool_args)
            elif tool_name == "molecule_name_search":
                function_result = molecule_name_search(tool_args)
            else:
                function_result = "" 

            print(f">>> function_result: {function_result}")

            # 将工具调用结果添加到消息列表
            messages.append({
                'role': 'tool',
                'tool_call_id': tool_call.id,
                'name': tool_name,
                'content': json.dumps(function_result)
            })

if __name__ == "__main__":
    final_result = run()

    with open(f"agent_final.log", "w") as fp:
        fp.write(f"{final_result}")
