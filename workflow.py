from settings import require_env
from typing import List, Literal, Optional

from openai import OpenAI
from pydantic import BaseModel, Field

from utils.pdf import upload_file_to_tos

client = OpenAI(
    api_key=require_env("ARK_API_KEY"),
    base_url="https://ark.cn-beijing.volces.com/api/v3",
)

bot_client = OpenAI(
    api_key=require_env("ARK_API_KEY"),
    base_url="https://ark.cn-beijing.volces.com/api/v3/bots",
)

class QueryGeneratorResponse(BaseModel):
    queries: List[str]


def query_generator(task_desc, n = 10):
    system_msg = {
        "role": "system",
        "content": (
            "You need to understand user task and generate possible queries which can be used in search engine to find related content"
            "Return ONLY valid JSON matching the provided schema; do not wrap it in Markdown."
        ),
    }
    user_msg = {
        "role": "user",
        "content": f"""\
**Instruction**
Extract a query list with {n} queries from following task description.
**Task Desription**
\"\"\"{task_desc}\"\"\"
""",
    }

    completion = client.beta.chat.completions.parse(
        model="ep-20250814194519-ss89j",
        messages=[system_msg, user_msg],
        response_format=QueryGeneratorResponse,
    )
    
    queries: QueryGeneratorResponse = completion.choices[0].message.parsed
    return queries


class MolecularProportion(BaseModel):
    molecular: str
    iupac: str
    proportion: float


class MolecularFormula(BaseModel):
    molecular_formula: List[MolecularProportion]


class MolecularFormulaList(BaseModel):
    molecular_formula_list: List[MolecularFormula]


def extract_moles_from_pdf(pdf_local_path, task_desc):
    pdf_url = upload_file_to_tos(pdf_local_path)
    system_msg = {"role": "system", "content": "Please analyze PDF content to answer question"}
    user_msg = {"role": "user", "content": f"{task_desc} {pdf_url}"}

    completion = bot_client.beta.chat.completions.parse(
        model="bot-20250814160900-2ms5r",
        messages=[system_msg, user_msg],
        #response_format=MolecularFormula,
    )

    formula = completion.choices[0].message
    return formula.content


def format_molecular_formula(task_desc):
    system_msg = {
        "role": "system",
        "content": "Please convert content into given format",
    }
    user_msg = {
        "role": "user",
        "content": f"{task_desc}",
    }

    completion = client.beta.chat.completions.parse(
        model="ep-20250814194519-ss89j",
        messages=[system_msg, user_msg],
        response_format=MolecularFormulaList,
    )
    
    formulas: MolecularFormulaList = completion.choices[0].message.parsed
    return formulas


if __name__ == "__main__":
#    queries = query_generator("""
#I want to design an electrolyte formula for power batteries with lithium iron phosphate cathodes and graphite anodes. Now I hope to find some papers about what molecules are currently used in the electrolyte formulas for such batteries and what their proportioning is.
#    """.strip())
#    print(queries)

    raw_formula = extract_moles_from_pdf('data/test_moleformula.pdf', 'Please read the PDF document and extract the electrolyte formulations mentioned in it. A formulation includes its constituent molecules and the proportion of each molecule. And for every molecule, please also provide an detail description of it.')
    print(raw_formula)

    formulas = format_molecular_formula(raw_formula)
    print(formulas)
    