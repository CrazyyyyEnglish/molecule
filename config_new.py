from utils.pdf import pdf_presign  


def get_pdf_presigned_url(file_path: str):
    """获取单个PDF的预签名URL"""
    return pdf_presign(file_path)


def batch_generate_pdf_links(numbers: list[int]) -> list[str]:
    # 1. 批量生成文件路径：120号单独适配，其他按原有嵌套格式
    file_paths = []
    for num in numbers:
        if num >= 120:
            # 120号的实际路径：无外层嵌套文件夹，直接指向文件
            file_path = f"navigator/pdf/S{num}.pdf"
        else:
            # 其他编号：保持原有"嵌套文件夹+文件"格式（如S118.pdf/S118.pdf）
            file_path = f"navigator/pdf/S0{num}.pdf/S0{num}.pdf"
        file_paths.append(file_path)
    
    # 2. 批量获取预签名URL（逻辑不变，兼容所有路径）
    all_urls = [
        get_pdf_presigned_url(path) 
        for path in file_paths
    ]
    
    return all_urls