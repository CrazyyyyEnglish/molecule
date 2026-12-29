from agent_other import agent_other
from config_new import batch_generate_pdf_links
import time
import os
import re


def batch_call_llm_by_5(urls: list[str], pdf_names: list[str]) -> list[dict]:
    """5篇一批调用agent，优化合格PDF提取逻辑"""
    batch_size = 5
    all_batch_results = []
    for i in range(0, len(urls), batch_size):
            batch_urls = urls[i:i+batch_size]
            batch_names = pdf_names[i:i+batch_size]
            batch_num = i // batch_size + 1
            batch_prompt = f"""I will provide you with 5 PDFs (one batch) via their URLs, perform the following judgment operations on them:
-Batch Number: {batch_num}
-PDF Names & URLs (each pair corresponds to one PDF):
{chr(10).join([f"- {name}: {url}" for name, url in zip(batch_names, batch_urls)])}

By accessing the PDF via the URL and reading the article, check whether each article includes the following tags (* is optional, others are mandatory)?
- lithium batteries 
description: The article is related to lithium batteries
- liquid electrolytes 
description:The article focuses on liquid electrolytes rather than solid electrolytes
- Electrolyte design
description: The article discusses the design of ionic liquid electrolytes to optimize the battery performance
- NCM material used for battery 
description: There is performance information about the battery which the cathode is NCM material 
- Solvation structure*
- Long-cycle-life Li pouch cell realization*
- Ionic conductivity optimization in electrolytes*

THINKING STEPS:
1. Read each article in this batch via its URL
2. For each PDF, mark whether it meets the requirements (true or false) after each tag
3. For each PDF, ultimately determine whether the document meets the requirements
4. Output a table for this batch. The table must include columns: PDF Name | Tag Name | true or false
   - List all 7 tags for the first PDF, then add a "Final Judgement (true/false)" row for it
   - Repeat the above for all 5 PDFs in the batch
5. If a PDF's final judgement is true, clearly list its nameat the end of the table"""

            final_output, messages, final_output_check = agent_other(batch_prompt.strip())

    #         try:
    #             final_output, messages, final_output_check = agent_other(batch_prompt.strip())
    #             final_output_str = str(final_output).lower()
    #             qualified_pdfs = []
    #             # 优化后的正则匹配
    #             match_pattern = r"pdf(s)?\s+with\s+final\s+judgement\s*[:=]\s*true\s*[:;,\.\s]*\s*(.*?)(?=$|[\n\r]+)"
    #             match_result = re.search(match_pattern, final_output_str, re.IGNORECASE | re.DOTALL)

    #             if match_result:
    #                 qualified_str = match_result.group(2).strip()
    #                 qualified_names_raw = re.split(r"[,\s]+", qualified_str)
    #                 qualified_names = [name.strip().lower() for name in qualified_names_raw if name.strip()]
    #                 qualified_pdfs = [name for name in batch_names if name.lower() in qualified_names]
                                
    #             all_batch_results.append({
    #                 "batch_num": batch_num,
    #                 "pdf_names": batch_names,
    #                 "qualified_pdfs": qualified_pdfs,
    #                 "llm_output": final_output,
    #                 "success": True
    #             })
    #             print(f"第{batch_num}批处理成功，符合要求的PDF：{qualified_pdfs}")
    #         except Exception as e:
    #             all_batch_results.append({
    #                 "batch_num": batch_num,
    #                 "pdf_names": batch_names,
    #                 "qualified_pdfs": [],
    #                 "llm_output": f"处理失败：{str(e)}",
    #                 "success": False
    #             })
    #             print(f" 第{batch_num}批处理失败")



# def summary_results_to_txt(batch_results: list[dict], save_dir: str = "./pdf_judgement_summaries") -> str: #将结果计入txt文件

#     # 1. 创建保存目录（不存在则创建）
#     if not os.path.exists(save_dir):
#         os.makedirs(save_dir)

#     # 2. 生成带时间戳的文件名（避免覆盖）
#     timestamp = time.strftime("%Y%m%d_%H%M%S", time.localtime())
#     txt_filename = f"pdf_judgement_summary_{timestamp}.txt"
#     txt_path = os.path.join(save_dir, txt_filename)

#     # 3. 统计整体信息（总批次、总PDF、符合要求的PDF）
#     total_batches = len(batch_results)
#     total_pdfs = sum(len(res["pdf_names"]) for res in batch_results)
#     total_qualified = sum(len(res["qualified_pdfs"]) for res in batch_results)
#     all_qualified_pdfs = [pdf for res in batch_results for pdf in res["qualified_pdfs"]]

#     # 4. 写入TXT内容（格式清晰，分块展示）
#     try:
#         with open(txt_path, "w", encoding="utf-8") as f:
#             # 写入头部信息
#             f.write("="*60 + "\n")
#             f.write(f"          PDF 标签判断结果汇总报告\n")
#             f.write(f"生成时间：{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}\n")
#             f.write(f"总批次：{total_batches} | 总PDF数量：{total_pdfs} | 符合要求的PDF数量：{total_qualified}\n")
#             f.write("="*60 + "\n\n")

#             # 写入符合要求的PDF列表（单独突出，方便快速查看）
#             f.write("【重点】所有符合要求的PDF（Final Judgement = True）：\n")
#             if all_qualified_pdfs:
#                 for idx, pdf in enumerate(all_qualified_pdfs, 1):
#                     f.write(f"  {idx}. {pdf}\n")
#             else:
#                 f.write("  无符合要求的PDF\n")
#             f.write("\n" + "-"*60 + "\n\n")

#             # 按批次写入详细结果
#             for res in batch_results:
#                 f.write(f"【第{res['batch_num']}批】\n")
#                 f.write(f"涉及PDF：{', '.join(res['pdf_names'])}\n")
#                 f.write(f"处理状态：{'成功' if res['success'] else '失败'}\n")
#                 f.write(f"本批符合要求的PDF：{', '.join(res['qualified_pdfs']) if res['qualified_pdfs'] else '无'}\n")
#                 f.write(f"LLM 详细判断结果：\n")
#                 # 处理LLM输出（可能是列表或字符串，统一转为字符串避免格式错乱）
#                 llm_content = "\n".join(res["llm_output"]) if isinstance(res["llm_output"], list) else str(res["llm_output"])
#                 f.write(f"{llm_content}\n")
#                 f.write("\n" + "-"*60 + "\n\n")

#         print(f"\n 汇总文件已保存至：{txt_path}")
#         return txt_path
#     except Exception as e:
#         print(f"写入汇总文件失败：{str(e)}")
#         return ""


# ---------------------- 主流程：一键执行“处理+汇总” ----------------------
if __name__ == "__main__":
    TARGET_PDF_NUMBERS = list(range(120, 125))

    PDF_URLS = batch_generate_pdf_links(TARGET_PDF_NUMBERS)

    PDF_NAMES = [f"S{num}.pdf" for num in TARGET_PDF_NUMBERS]

    batch_results = batch_call_llm_by_5(PDF_URLS, PDF_NAMES)
    
    # summary_results_to_txt(batch_results)

    print("\n完成！")       