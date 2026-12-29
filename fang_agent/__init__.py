"""
配方PDF解析与评分系统
=====================

功能模块：
- name.py: PDF文件自动化重命名工具
- scoring.py: 配方评分算法模块
- fang_workflow.py: 完整工作流脚本（PDF解析 → 数据提取 → 评分 → 输出）

使用方法：
1. 运行 name.py 重命名PDF文件
2. 运行 fang_workflow.py 执行完整工作流
"""

__version__ = "1.0.0"
__author__ = "Molecule Navigator Team"

from .scoring import score_all_formulas, generate_scoring_report, SCORING_DIMENSIONS

__all__ = [
    'score_all_formulas',
    'generate_scoring_report', 
    'SCORING_DIMENSIONS'
]
