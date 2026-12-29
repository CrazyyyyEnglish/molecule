import os
import glob
from pathlib import Path
# 导入Python 3.9兼容的联合类型注解
from typing import Union, Dict, List

from settings import PROJECT_ROOT

# 定义PDF文件所在的根目录（Windows路径格式）
PDF_ROOT_DIR = os.getenv("PDF_DIR", str(PROJECT_ROOT / "data"))


def read_local_pdf(file_name: str, read_mode: str = "rb") -> Union[bytes, str]:
    """
    读取指定名称的本地PDF文件

    Args:
        file_name: PDF文件名（如"S000.pdf"）
        read_mode: 读取模式，"rb"为二进制模式（推荐PDF使用），"r"为文本模式

    Returns:
        文件内容（二进制字节流或字符串）

    Raises:
        FileNotFoundError: 文件不存在时抛出异常
        Exception: 读取文件时的其他异常
    """
    # 拼接完整文件路径
    file_path = os.path.join(PDF_ROOT_DIR, file_name)

    # 检查文件是否存在
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF文件不存在：{file_path}")

    # 检查是否是PDF文件
    if not file_name.lower().endswith(".pdf"):
        raise ValueError(f"{file_name} 不是PDF格式文件")

    # 读取文件内容
    try:
        with open(file_path, read_mode) as f:
            file_content = f.read()
        return file_content
    except Exception as e:
        raise Exception(f"读取文件失败：{e}")


def list_all_pdf_files(pattern: str = "S*.pdf") -> List[str]:
    """
    列出指定目录下所有符合命名规则的PDF文件

    Args:
        pattern: 文件匹配模式，默认匹配"S开头+任意字符+.pdf"（如S000.pdf、S001.pdf）

    Returns:
        符合条件的PDF文件名称列表
    """
    # 拼接匹配路径
    search_pattern = os.path.join(PDF_ROOT_DIR, pattern)
    # 获取所有匹配的文件路径
    pdf_file_paths = glob.glob(search_pattern)
    # 仅保留文件名（去掉路径）
    pdf_file_names = [os.path.basename(path) for path in pdf_file_paths]
    return pdf_file_names


def batch_read_pdf_files(pattern: str = "S*.pdf") -> Dict[str, bytes]:
    """
    批量读取指定目录下符合规则的所有PDF文件

    Args:
        pattern: 文件匹配模式

    Returns:
        字典，key为文件名，value为文件二进制内容
    """
    pdf_files = list_all_pdf_files(pattern)
    pdf_contents = {}

    for file_name in pdf_files:
        try:
            content = read_local_pdf(file_name)
            pdf_contents[file_name] = content
            print(f"成功读取文件：{file_name}")
        except Exception as e:
            print(f"读取文件 {file_name} 失败：{e}")

    return pdf_contents


if __name__ == "__main__":
    # 示例1：读取单个PDF文件（如S000.pdf）
    try:
        pdf_content = read_local_pdf("S000.pdf")
        print(f"成功读取 S000.pdf，文件大小：{len(pdf_content)} 字节")
    except Exception as e:
        print(f"读取单个文件失败：{e}")

    print("-" * 50)

    # 示例2：列出所有S开头的PDF文件
    all_pdf_files = list_all_pdf_files()
    print(f"找到的PDF文件列表：{all_pdf_files}")

    print("-" * 50)

    # 示例3：批量读取所有S开头的PDF文件
    batch_contents = batch_read_pdf_files()
    print(f"批量读取完成，成功读取 {len(batch_contents)} 个PDF文件")