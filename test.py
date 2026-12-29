from settings import require_env
import os
import re
import time
import pandas as pd
from volcenginesdkarkruntime import Ark


# -------------------------- 新增：检测文件是否被占用（解决权限拒绝核心） --------------------------
def is_file_locked(file_path):
    """检测Excel文件是否被其他程序（如Excel）占用"""
    if not os.path.exists(file_path):
        return False
    try:
        # 尝试以读写模式打开文件，能打开则未被占用
        with open(file_path, 'r+') as f:
            return False
    except PermissionError:
        return True
    except Exception:
        return False


# -------------------------- 1. 获取当前批次号（核心：自动计数） --------------------------
def get_current_batch_num(excel_path):
    """
    读取Excel文件，计算当前应写入的批次号（无文件则返回1）
    """
    try:
        # 读取已有Excel，获取最大批次号
        df = pd.read_excel(excel_path, engine='openpyxl')
        if '批次' in df.columns:
            # 提取批次号（如“第一批次”→1，“第二批次”→2）
            batch_nums = []
            for batch_name in df['批次'].unique():
                match = re.search(r'第(\d+)批次', batch_name)
                if match:
                    batch_nums.append(int(match.group(1)))
            if batch_nums:
                return max(batch_nums) + 1  # 下一个批次
    except FileNotFoundError:
        # 文件不存在，首次运行→第一批次
        pass
    except Exception as e:
        print(f"读取批次号失败，默认第一批次：{e}")
    return 1


# -------------------------- 2. 调用大模型获取RGB值 --------------------------
def get_sad_rgb_values():
    # 初始化Ark客户端
    client = Ark(
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        api_key=require_env("ARK_API_KEY"),
    )

    # 调用大模型
    response = client.chat.completions.create(
        model="doubao-seed-1-8-251228",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text",
                     "text": "请列举20个最能代表悲伤的RGB值。输出格式为（x，x，x），避免额外的解释或信息"},
                ],
            }
        ],
        temperature=0.7,
        max_tokens=200
    )

    # 提取并清理结果（正则精准匹配RGB值）
    rgb_text = response.choices[0].message.content.strip()
    rgb_pattern = re.compile(r'\((\d+)[，,]\s*(\d+)[，,]\s*(\d+)\)')
    rgb_matches = rgb_pattern.findall(rgb_text)

    return rgb_matches[:20]  # 确保只取20个


# -------------------------- 3. 分批次保存Excel（修复权限问题+稳定追加） --------------------------
def export_rgb_to_excel(rgb_matches, excel_path):
    # 1. 获取当前批次号
    batch_num = get_current_batch_num(excel_path)
    batch_name = f"第{batch_num}批次"
    print(f"📌 当前写入批次：{batch_name}")

    # 2. 构造结构化数据（含批次标注）
    rgb_data = []
    for idx, (r, g, b) in enumerate(rgb_matches, 1):
        rgb_data.append({
            "批次": batch_name,
            "序号": idx,
            "R值": int(r),
            "G值": int(g),
            "B值": int(b),
            "完整RGB": f"({r},{g},{b})"
        })
    df_new = pd.DataFrame(rgb_data)

    # 3. 写入Excel（替换原追加模式，解决权限问题）
    try:
        # 检测文件是否被占用
        if is_file_locked(excel_path):
            print(f"⚠️  错误：Excel文件「{excel_path}」被占用（可能已打开）！")
            print("👉 请先关闭Excel中的该文件，再重新运行程序")
            # 容错：生成应急备份文件，避免数据丢失
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            backup_path = os.path.join(os.path.dirname(excel_path), f"悲伤情绪RGB值_批次{batch_num}_备份_{timestamp}.xlsx")
            df_new.to_excel(backup_path, sheet_name='悲伤情绪RGB值', index=False, engine='openpyxl')
            print(f"✅ 本次批次数据已应急保存到：{backup_path}")
            return

        # 读取历史数据 + 合并新数据（替代原追加模式）
        if os.path.exists(excel_path):
            df_old = pd.read_excel(excel_path, engine='openpyxl')
            df_all = pd.concat([df_old, df_new], ignore_index=True)  # 合并历史+新数据
        else:
            df_all = df_new  # 首次运行直接用新数据

        # 重新写入完整数据（稳定无锁，避免追加问题）
        df_all.to_excel(excel_path, sheet_name='悲伤情绪RGB值', index=False, engine='openpyxl')

        print(f"✅ 成功！{batch_name}已追加到：{excel_path}")
        print(f"本次写入{len(df_new)}条RGB值，累计{len(df_all)}条数据")
    except Exception as e:
        print(f"❌ 写入Excel失败：{str(e)}")
        # 终极容错：单独保存本次批次
        emergency_path = os.path.join(os.path.dirname(excel_path), f"第{batch_num}批次_RGB值_应急保存.xlsx")
        df_new.to_excel(emergency_path, index=False, engine='openpyxl')
        print(f"⚠️  本次批次数据已应急保存：{emergency_path}")


# -------------------------- 执行主逻辑 --------------------------
if __name__ == "__main__":
    # 获取桌面Excel路径
    if os.name == 'nt':
        desktop_path = os.path.join(os.environ['USERPROFILE'], 'Desktop')
    else:
        desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
    excel_path = os.path.join(desktop_path, "悲伤情绪RGB值.xlsx")

    try:
        # 1. 获取RGB值
        rgb_matches = get_sad_rgb_values()
        if not rgb_matches:
            print("❌ 未提取到有效的RGB值")
        else:
            # 2. 分批次追加写入Excel
            export_rgb_to_excel(rgb_matches, excel_path)
    except Exception as e:
        print(f"❌ 程序执行失败：{str(e)}")