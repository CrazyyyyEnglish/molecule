from settings import require_env
import json
import requests
from typing import List
from multiprocessing import Pool
import os
import tempfile
import tiktoken
from volcenginesdkarkruntime import Ark  # 修改：使用Ark而不是OpenAI

# ✅ 绝杀1：极限安全截断，阈值压到【1200】，这是火山8192的绝对不死值，文本Token焊死
def truncate_text_token(text, max_token=1200):
    encoding = tiktoken.get_encoding("cl100k_base")
    tokens = encoding.encode(text)
    if len(tokens) > max_token:
        tokens = tokens[:max_token]
        text = encoding.decode(tokens)
        text += "\n【保留核心参数】"
    return text

from system_prompt import SYSTEM_PROMPT
from endpoints import ENDPOINTS
from utils.search import SearchApiHubClient, VKingDBSearch

API_KEY = require_env("ARK_API_KEY")
MODEL_NAME = "doubao-seed-1-8-251228"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {API_KEY}"
}

# 初始化需要的对象 - 使用与agents一致的Ark客户端
ark_client = Ark(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=require_env("ARK_API_KEY"),
)

TOOLS = [
    {
        "type": "function",
        "name": "pdf_search",
        "description": "PDF search",
        "parameters": {"type": "object", "properties": {"queries": {"type": "list[str]", "description": "PDF search"}}, "required": ["queries"]}
    },
    {
        "type": "function",
        "name": "global_dict_set_kv", "description": "set kv", "parameters": {"type": "object", "properties": {"kv": {"type": "dict[str, str]", "description": "kv"}}, "required": ["kv"]}
    },
    {
        "type": "function",
        "name": "global_dict_get_key", "description": "get key", "parameters": {"type": "object", "properties": {"key": {"type": "str", "description": "key"}}, "required": ["key"]}
    },
    {
        "type": "function",
        "name": "global_dict_count", "description": "count", "parameters": {"type": "object"}}
    ,
    {
        "type": "function",
        "name": "pdf_extractor",
        "description": "Extract lithium battery parameters ONLY, pure text, no images", # ✅ 绝杀2：工具描述改短，减少工具元数据Token消耗
        "parameters": {"type": "object", "properties": {
            "task": {"type": "str", "description": "Only extract battery params, pure text"},
            "links": {"type": "list[str]", "description": "pdf link"}},"required": ["task", "links"]}
    },
    {
        "type": "function",
        "name": "molecule_name_search",
        "description": "search molecule",
        "parameters": {"type": "object", "properties": {"names": {"type": "list[str]", "description": "molecule name"}}, "required": ["names"]}
    }
]

def pdf_search(args):
    queries = args["queries"]
    print('>>> pdf_search : queries\n', '\n'.join(queries))
    client = SearchApiHubClient(require_env("SEARCH_API_KEY"), "seed_foundation", "seed_ai_for_science")
    p2 = client.scholar_search(queries)
    result = []
    for k, v in p2.items():
        query_result = [{"url": item["url"], "title": item["title"]} for item in v]
        result.append({"query": k, "results": query_result})
    return {"search_result": result}

def _pdf_extract(t, l):
    try:
        # 检查l是否为bytes类型（即本地PDF内容）
        if isinstance(l, bytes):
            # 如果是bytes类型，我们不直接处理PDF内容，而是告知LLM已提供PDF内容
            # 实际的PDF处理应该由调用此工具的agent完成
            system_msg = {"role": "system", "content": SYSTEM_PROMPT}
            user_msg = {"role": "user", "content": f"{t} 请从已提供的PDF内容中提取所需信息"}
            
            completion = ark_client.chat.completions.create(
                model=ENDPOINTS['pdf_reader'],
                messages=[system_msg, user_msg],
                max_tokens=1200,
                temperature=0.0
            )
            formula = completion.choices[0].message
            res_content = truncate_text_token(formula.content, max_token=1200)
            return res_content
        else:
            # 原有的URL处理逻辑
            system_msg = {"role": "system", "content": SYSTEM_PROMPT}
            user_msg = {"role": "user", "content": f"{t} {l}"}
            
            completion = ark_client.chat.completions.create(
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

def molecule_name_search(args):
    names = args["names"]
    data_name = "pubchem_name_smiles_data"
    data_index = "pubchem_name"
    vkingdb_client = VKingDBSearch(require_env("VIKINGDB_AK"), require_env("VIKINGDB_SK"), data_name, data_index)
    result = []
    for name in names:
        name_result = [item.fields for item in vkingdb_client.search(name)][:1]
        result.append({"name": name, "search_result": name_result})
    return {"molecule_name_search_result": result}

class GlobalDict:
    def __init__(self):self._dict = {}
    def set_kv(self, kv):
        c1 = len(self._dict)
        [self._dict.update({k:v}) for k,v in kv.items()]
        return {"count_before_set": c1, "count_after_set": len(self._dict)}
    def get_kv(self, key): return {"key": key, "value": self._dict.get(key)}
    def count(self): return {"count": len(self._dict)}

global_dict = GlobalDict()
global_funcs = {
    'pdf_search': lambda args: pdf_search(args),
    'pdf_extractor': lambda args: pdf_extractor(args),
    'molecule_name_search': lambda args: molecule_name_search(args),
    'global_dict_set_kv': lambda args: global_dict.set_kv(args['kv']),
    'global_dict_get_key': lambda args: global_dict.get_kv(args['key']),
    'global_dict_count': lambda args: str(global_dict.count())
}

def exec_tool(tool_call):
    try:
        args = json.loads(tool_call.arguments)
        return global_funcs[tool_call.name](args)
    except Exception as e:
        return f"Tool Error: {str(e)}"