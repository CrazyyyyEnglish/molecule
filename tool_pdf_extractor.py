from settings import require_env
import json
import os
from urllib.parse import urlparse
from multiprocessing import Pool
from openai import OpenAI, AzureOpenAI
from endpoints import ENDPOINTS
from utils.pdf_parsing import pdf_to_images_pymupdf
from PIL import Image
import base64

from utils.pdf import download_file_from_tos

def get_filename_from_url(url):
    parsed_url = urlparse(url)
    path = parsed_url.path
    filename = path.split('/')[-1]
    return filename

def encode_image_to_base64(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")

    
def encode_images(img_list):
    image_url = []
    try:
        for img_p in img_list:
            im = Image.open(img_p)
            image_format = im.format.lower()
            base64_encoded = encode_image_to_base64(img_p)
            image_url.append(f"data:image/{image_format};base64,{base64_encoded}")
        return image_url
    except Exception as e:
        print(f"Error: {e}")
    return None
    
def vlm_pdf_extract(t, l):
    file_name = get_filename_from_url(l)
    local_path = "./data/tmp"
    pdf_path = './data/tmp/' + file_name
    if not os.path.exists(pdf_path):
        download_file_from_tos(file_name, local_path)
    
    pdf_img_path_list = pdf_to_images_pymupdf(pdf_path, output_dir=f"./data/tmp/{file_name.split('.')[0]}", dpi=200)

    if pdf_img_path_list is None or len(pdf_img_path_list) == 0:
        return "Error: Convert PDF to Image Failed"
    
    image_list = encode_images(pdf_img_path_list)
    if image_list is None:
        return "Error: Encode Image Failed"

    content = []
    content.append({"type": "text", "text": t})
    for img in image_list:
        content.append(
            {
                "type": "image_url", 
                "image_url": {
                    'url': img
                }
            }
        )

    client = OpenAI(
        api_key=require_env("ARK_API_KEY"),
        base_url="https://ark.cn-beijing.volces.com/api/v3",
    )
    
    response = client.chat.completions.create(
        model=ENDPOINTS["seed1.6_vision_0815"],
        messages=[
            {
                "role": "user",
                "content": content
            }
        ],
        extra_headers={'x-is-encrypted': 'true'},
        temperature=0,
        top_p=0.7,
        max_tokens=16384
    )
    return response


def pdf_extract(t, l, m):
    try:
        system_msg = {"role": "system", "content": "Please analyze PDF content to answer question"}
        user_msg = {"role": "user", "content": f"{t} {l}"}

        if m == "gcp-claude4.1-opus":
            ak = os.environ["claude_api_key"]
            bot_client = AzureOpenAI(
                azure_endpoint="https://search-va.byteintl.net/gpt/openapi/online/v2/crawl/openai/deployments/gpt_openapi",
                api_version= "2024-03-01-preview",
                api_key = os.environ["claude_api_key"],
            )
            # claude 不支持直接传入 tos url，需要先下载到本地
            file_name = get_filename_from_url(l)
            local_path = "./data/tmp"
            download_file_from_tos(file_name, local_path)

            completion = bot_client.chat.completions.create(
                model="gcp-claude4.1-opus",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": [
                        {"type": "text", "text": t},
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": encode_image_to_base64("./data/tmp/" + file_name)
                            }
                        }
                    ]}
                ],
                max_tokens=4095,
            ) 

        elif m == "gemini-2.5-pro":
            ak = os.environ["gemini_api_key"]
            bot_client = OpenAI(
                base_url="https://search-va.byteintl.net/gpt/openapi/online/v2/crawl/openai/deployments/gpt_openapi",
                api_key=ak,
                default_headers={
                    "Api-Key": ak,
                },
            )
            completion = bot_client.chat.completions.create(
                model="gemini-2.5-pro",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": t
                            },
                            {
                                "type": "file_url",
                                "file_url": {
                                    "mime_type": "application/pdf",
                                    "url": l
                                }
                            }
                        ]
                    }
                ],     
                max_tokens=16384)  
        elif m == "seed1.6llm":
            bot_client = OpenAI(
                api_key=os.environ["seed_api_key"],
                base_url="https://ark.cn-beijing.volces.com/api/v3/bots",
            )
            completion = bot_client.beta.chat.completions.parse(
                model=ENDPOINTS['pdf_reader'],
                messages=[system_msg, user_msg],
            )
        elif m == "seed1.6vlm":
            completion = vlm_pdf_extract(t, l)
        else:
            raise ValueError(f"Unknown model name: {m}")
        
        return completion.choices[0].message.content
    except Exception as e:
        return str(e)