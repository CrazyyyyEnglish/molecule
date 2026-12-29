"""
自动化重命名 data_fang 文件夹中的 PDF 文件
将文件按顺序重命名为 F001, F002, F003... 格式
"""

import os
from pathlib import Path


def rename_pdf_files():
    """
    重命名 data_fang 文件夹中的所有 PDF 文件
    命名规则：F001.pdf, F002.pdf, F003.pdf ...
    """
    # 获取项目根目录和 data_fang 文件夹路径
    project_root = Path(__file__).parent
    data_dir = project_root / "data_fang"
    
    # 检查文件夹是否存在
    if not data_dir.exists():
        print(f"错误：文件夹不存在 - {data_dir}")
        return
    
    # 获取所有 PDF 文件并按原文件名排序（确保一致性）
    pdf_files = sorted([f for f in data_dir.iterdir() if f.suffix.lower() == '.pdf'])
    
    if not pdf_files:
        print("未找到 PDF 文件")
        return
    
    print(f"找到 {len(pdf_files)} 个 PDF 文件")
    print("-" * 60)
    
    # 重命名文件
    success_count = 0
    error_count = 0
    
    for index, old_path in enumerate(pdf_files, start=1):
        # 生成新文件名：F001, F002, ..., F999
        new_filename = f"F{index:03d}.pdf"
        new_path = data_dir / new_filename
        
        try:
            # 如果目标文件已存在，先跳过
            if new_path.exists() and new_path != old_path:
                print(f"⚠️  跳过（文件已存在）: {new_filename}")
                error_count += 1
                continue
            
            # 重命名文件
            old_path.rename(new_path)
            print(f"✓ {old_path.name:50s} → {new_filename}")
            success_count += 1
            
        except Exception as e:
            print(f"✗ 重命名失败: {old_path.name}")
            print(f"  错误信息: {str(e)}")
            error_count += 1
    
    # 打印统计信息
    print("-" * 60)
    print(f"重命名完成！")
    print(f"  成功: {success_count} 个文件")
    print(f"  失败: {error_count} 个文件")
    print(f"  总计: {len(pdf_files)} 个文件")


if __name__ == "__main__":
    print("=" * 60)
    print("开始重命名 data_fang 文件夹中的 PDF 文件")
    print("=" * 60)
    rename_pdf_files()
    print("=" * 60)
