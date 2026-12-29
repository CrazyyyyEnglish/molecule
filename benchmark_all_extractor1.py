import json
from typing import List, Dict, Union
from agent_other import agent_other
from other_parameters import battery_other_parameters_formatter
from benchmark_pdf_extractor1 import formulations
from config import PDF_LINK1
from clean import clean_anomalous_values, count_anomalous_values


final_output, messages,final_output_check= agent_other(f"""
First, use benchmark_pdf_extractor1 to extract electrolyte formulas.
Then you must not work about electrolyte formula anymore,please Help extract information and develop the other parameters list for lithium metal batteries assembled with the given electrolyte by read PDF from given link
 # ! Attention !Core Rule: 1.The formulation name has been given in advance and The use of relevant tools to search for information about the electrolyte is prohibited
                           2. The parameters of the battery corresponding to the recommended electrolyte formula is the focus of the search and they for sure has been showed in PDF , please find them and list.
                           3.THE STEPS:
                           -step1,extract as much as possible batteries about  {json.dumps(formulations, indent=2)} the PDF mentioned,not just the correspond to recommended ones.
                           -step2,According to whether the corresponding electrolyte formula is recommended to sort the batteries, the recommended ones take priority
                           -step3,use PDF extract tool to list regarding information，search for information on one battery at a time.
                           -step4,when entering data, check whether it correctly corresponds to the battery name and electrolyte formula
                          This is a complete process. I need you to ensure that one battery corresponds to a complete thinking and search process（step3 and step4）
                           4. when the data(loading,C-rate,temperature,extreme_temperature,impressed_pressure and test results) is missing,just output as None or 0.0.
                           5. if the data is clear,it must have the corresponding unit rather than "UNKNOWN"
                          !6!.After all the content is generated, When a large number of 1.0 (excluding c-rate and Cathode_active_material) and negative numbers occur, check whether none should be output.
## Key Notes: 1 Forbidden to scan or analyze any electrolyte formula (composition, proportion, structure, etc.). Just use the {json.dumps(formulations, indent=2)}
              2. Extract only the "battery-grade information" using lithium batteries from the PDF and organize it into a list as required.
              3. When entering information, carefully check it. It's better to output null than incorrect information
- PDF link : {PDF_LINK1}
- For each battery, the information includes:
  - The corresponding formulation name
  - Battery name,node material// cathode material kind of cell(coin or pouch)
  - Assembly type (coin/pouch; note if inferred)
  - Cathode, anode, separator materials (include abbreviations and full names)
  - Cathode active material areal loading (original units)
  - electrolyte_loading
  - Test conditions: C-rate (The ratio of the current used to charge or discharge a battery to its rated capacity, usually expressed as a multiple of C), and temperature (The temperature at which the battery is tested,If not mentioned, it is defaulted to 25）,extreme temperature and the impressed pressure.
  - Test results: initial CE, cycle number, CE, decay rate, initial capacity, capacity retention,energy density
  - Source (section/page number)
- The output of the battery information shall follow the order in which they appear in the article and be marked with their respective sources and be a list.
- Present each battery as a distinct section. List each attribute on its own line. Mark recommendations if specified in the PDF.
""".strip())

print('>> Final Output of LLM:\n')
all_content = '\n'.join(final_output)
otherparameters = battery_other_parameters_formatter(all_content)
print('>> All Content:\n', all_content)

formatted_json = battery_other_parameters_formatter(all_content)

# 解析JSON字符串为Python字典，进行异常值清理
try:
    otherparameters_dict = json.loads(formatted_json)
except json.JSONDecodeError as e:
    print(f"Error decoding JSON: {e}")
    otherparameters_dict = {}

# 统计异常值数量
anomalous_count = count_anomalous_values(otherparameters_dict)
    
# 如果异常值数量大于等于4个，则进行清理
if anomalous_count >= 4:
    true_otherparameters_dict = clean_anomalous_values(otherparameters_dict)
else:
    true_otherparameters_dict = otherparameters_dict

true_formatted_json = json.dumps(true_otherparameters_dict, indent=2, ensure_ascii=False)


print('otherparameters =')
print(true_formatted_json)