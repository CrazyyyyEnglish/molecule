from settings import require_env
#!/usr/bin/env python3

import requests
import time
import json
from typing import Dict, Any, List

from volcengine.viking_db.IndexClient import IndexClient
from volcengine.viking_db.common import Text


class SearchApiHubClient():
    def __init__(self, api_key, traffic_group, traffic_id):
        self.api_key = api_key
        self.traffic_group = traffic_group
        self.traffic_id = traffic_id
        self.url = "https://gpt.bytedance.net/admin/prompt/apihub/fc_proxy"
        self.headers = {
            "api-key": self.api_key,
            "Content-Type": "application/json"
        }

    def _call_api_hub(self, name, input_params):
        data = {
            "version": 1,
            "name": name,
            "input_params": input_params
        }
        if name == "GeneralSearch":
            data["api_id"] = "6268"

        response = requests.post(self.url, headers=self.headers, json=data)
        if response.status_code != 200:
            raise Exception(f"Failed to call API Hub: {response.status_code} {response.text} {response.headers}")
        return response.json()

    def general_search_only_query(self, query_list: List[str], limit: int = 10, snippet_max_len: int = 100,
                                  snippet_mode: str = "full"):
        search_request_list = [
            {
                "query": query,
                "pagination": {
                    "limit": limit
                },
                "snippet": {
                    "max_len": snippet_max_len,
                    "mode": snippet_mode
                }
            }
            for query in query_list
        ]
        input_params = {"search_request_list": search_request_list}
        return self.general_search(input_params)

    def general_search(self, input_params: Dict[str, Any]):
        client_info = {
            "traffic_group": self.traffic_group,
            "traffic_id": self.traffic_id
        }

        for search_request in input_params["search_request_list"]:
            search_request["client_info"] = client_info

        result = self._call_api_hub("GeneralSearch", json.dumps(input_params))

        print("log_id:", result.get("log_id", ""))
        search_result = json.loads(result.get("data", {}).get("result", {}))

        if len(input_params["search_request_list"]) != len(search_result["search_response_list"]):
            print("search result not match")
            return {}

        return search_result


# Search vkingdb to get similiar molecule name.
class VKingDBSearch():
    def __init__(self, ak: str, sk: str, data_name: str, data_index: str):
        self.index_client = IndexClient(
            data_name, data_index,
            "api-vikingdb.volces.com", "cn-beijing",
            ak, sk, "http")

    def search(self, key: str, limit: int = 10, output_fields: List[str] = None):
        if output_fields is None:
            output_fields = ["iupac_name", "smiles", "inchikey", "name"]

        return self.index_client.search_by_text(
            Text(text=key),
            limit=limit,
            output_fields=output_fields
        )


if __name__ == "__main__":
    client = SearchApiHubClient(require_env("SEARCH_API_KEY"), "seed_foundation", "seed_ai_for_science")
    p2 = client.general_search({
        "search_request_list": [
            {
                "query": "lithium metal batteries dendrite growth electrolyte interface",
                "pagination": {
                    "limit": 10
                },
                "snippet": {
                    "max_len": 100,
                    "mode": "full"
                }
            }
        ]
    })

    print(json.dumps(p2, indent=2))

    # Search vkingdb to get similiar molecule name.
    data_name = "pubchem_name_smiles_data"
    data_index = "pubchem_name"

    vkingdb_client = VKingDBSearch(require_env("VIKINGDB_AK"), require_env("VIKINGDB_SK"), data_name, data_index)

    p3 = vkingdb_client.search(
        "3-[7-[(4-carbamimidoylphenyl)methoxy]-1-ethyl-2,5-dioxo-3H-1,4-benzodiazepin-4-yl]propanoic acid")

    for index, item in enumerate(p3):
        print(f"---------{index}---------")
        for k, v in item.fields.items():
            print(k, v)
