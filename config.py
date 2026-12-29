import os
from pathlib import Path
from typing import Union

from settings import PROJECT_ROOT


# Override PDF_DIR in .env when the PDFs live outside this repository.
LOCAL_PDF_DIR = Path(os.getenv("PDF_DIR", str(PROJECT_ROOT / "data"))).expanduser()
PDF_PREFIX = "S"
PDF_SUFFIX = "pdf"


# -------------------------- 核心函数（修复类型注解） --------------------------
def get_local_pdf_by_number(file_number: Union[int, str], return_content: bool = True) -> Union[bytes, str]:
    """
    根据序号获取本地对应PDF文件（自动补零为3位，如83→083→S083.pdf）

    Args:
        file_number: PDF文件序号（如124、118、83，支持整数/字符串）
        return_content: 是否返回文件内容（True），False则返回文件完整路径

    Returns:
        若return_content=True：PDF文件二进制内容；False：文件完整路径
    Raises:
        FileNotFoundError: 对应序号的PDF文件不存在
        Exception: 读取文件失败
    """
    # 1. 序号格式化：补零为3位（如83→083，124→124）
    # 兼容字符串类型的序号（如传入"83"）
    formatted_number = f"{int(file_number):03d}"
    # 2. 拼接文件名（如S + 083 + .pdf → S083.pdf）
    pdf_file_name = f"{PDF_PREFIX}{formatted_number}.{PDF_SUFFIX}"
    # 3. 拼接本地完整路径
    pdf_full_path = LOCAL_PDF_DIR / pdf_file_name

    # 4. 检查文件是否存在
    if not os.path.exists(pdf_full_path):
        raise FileNotFoundError(f"未找到序号 {file_number} 对应的PDF文件：{pdf_full_path}")

    # 5. 返回路径 或 读取并返回文件内容
    if not return_content:
        return str(pdf_full_path)  # 仅返回路径
    else:
        try:
            with open(pdf_full_path, "rb") as f:
                pdf_content = f.read()
            return pdf_content  # 返回文件二进制内容
        except Exception as e:
            raise Exception(f"读取序号 {file_number} 的PDF文件失败：{e}")


# Compatibility paths for older benchmark scripts. These are path strings and
# are resolved lazily, so importing this module never reads a PDF.
PDF_LINK1 = str(LOCAL_PDF_DIR / "S124.pdf")
PDF_LINK2 = str(LOCAL_PDF_DIR / "S118.pdf")
PDF_LINK3 = str(LOCAL_PDF_DIR / "S119.pdf")
PDF_LINK4 = str(LOCAL_PDF_DIR / "S083.pdf")
PDF_LINK5 = str(LOCAL_PDF_DIR / "S092.pdf")

