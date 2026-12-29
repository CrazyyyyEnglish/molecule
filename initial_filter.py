"""Initial PDF screening for high-voltage adaptation.

This module calls the existing Ark/LLM API and filters PDF documents
based on whether they describe high-voltage adaptation for lithium battery electrolytes.
"""

import re
from typing import List, Dict
from config_new import batch_generate_pdf_links
from agent_other import agent_other


def build_high_voltage_prompt(batch_num: int, pdf_names: List[str], urls: List[str]) -> str:
    pdf_items = "\n".join([f"- {name}: {url}" for name, url in zip(pdf_names, urls)])
    prompt = f"""You are a PDF classification assistant.

Batch Number: {batch_num}
Please analyze each PDF document and determine whether the paper demonstrates evidence of high-voltage adaptation for lithium battery electrolytes.

For each PDF, answer the following:
1. Does the article discuss high-voltage adaptation for electrolyte or battery materials? true or false
2. Provide a short reason for the conclusion.

The output must include one row for each PDF with:
- PDF Name
- High Voltage Adaptation
- Reason

PDFs:
{pdf_items}

Use English only, and keep the answer concise."
"""
    return prompt


def extract_final_judgement(output: str, pdf_name: str) -> str:
    """Try to extract a final true/false judgement for one PDF from LLM output."""
    output_lower = output.lower()
    # Look for explicit lines containing PDF name and true/false
    patterns = [
        rf"{re.escape(pdf_name.lower())}.*?(true|false)",
        rf"high voltage adaptation.*?(true|false)",
        rf"final judgement.*?(true|false)",
    ]
    for pattern in patterns:
        match = re.search(pattern, output_lower)
        if match:
            return match.group(1).strip()
    # Fallback: search first true/false occurrence
    fallback = re.search(r"\b(true|false)\b", output_lower)
    return fallback.group(1).strip() if fallback else "unknown"


def batch_filter_high_voltage_pdfs(urls: List[str], pdf_names: List[str], batch_size: int = 5) -> List[Dict[str, str]]:
    """Filter PDFs in batches using the API and return judgement results."""
    results: List[Dict[str, str]] = []
    for i in range(0, len(urls), batch_size):
        batch_urls = urls[i : i + batch_size]
        batch_names = pdf_names[i : i + batch_size]
        batch_num = i // batch_size + 1

        prompt = build_high_voltage_prompt(batch_num, batch_names, batch_urls)
        final_output, _, _ = agent_other(prompt.strip())
        raw_output = final_output[0] if final_output else ""

        for pdf_name in batch_names:
            judgement = extract_final_judgement(raw_output, pdf_name)
            results.append(
                {
                    "pdf_name": pdf_name,
                    "high_voltage_adaptation": judgement,
                    "raw_output": raw_output,
                }
            )

    return results


def print_filter_results(results: List[Dict[str, str]]) -> None:
    print("High voltage adaptation filter results:")
    print("---------------------------------------")
    for item in results:
        print(f"{item['pdf_name']}: {item['high_voltage_adaptation']}")
        print(f"Reason / Raw output snippet: {item['raw_output'][:320].strip()}")
        print()


if __name__ == "__main__":
    # Default PDF numbers can be adjusted as needed
    target_pdf_numbers = list(range(120, 125))
    pdf_urls = batch_generate_pdf_links(target_pdf_numbers)
    pdf_names = [f"S{num}.pdf" for num in target_pdf_numbers]

    results = batch_filter_high_voltage_pdfs(pdf_urls, pdf_names)
    print_filter_results(results)
