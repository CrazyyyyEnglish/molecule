from agent import agent
from config import PDF_LINK1, PDF_LINK2, PDF_LINK3, PDF_LINK4, PDF_LINK5


final_output, messages,final_output_check = agent(f""""
I will provide you with five PDFS. For each document, you need to distill the attributes using 7 to 8 words or phrases.
- PDF link : {PDF_LINK1}
- PDF link : {PDF_LINK2}
- PDF link : {PDF_LINK3}
- PDF link : {PDF_LINK4}
- PDF link : {PDF_LINK5}
Genaral rules:
- Use the available tools to parse and describe the pdf as required for the task.
- The given word must be a superordinate word, which means this attribute can be reflected in similar literature.
- There can be partial repetition of content among the given words, but there should be no situation where two words are basically the same.
- List the given words in an orderly manner in a table.
- The last item in the table is the judgment on this issue: whether there is data about the NMC-Li battery information, output true or false
""".strip())

if isinstance(final_output, list) and len(final_output) > 0:
    table_content = final_output[0]  
    print('>> Final Output of LLM:\n', table_content) 
else:
    print('>> Final Output of LLM:\n', final_output) 