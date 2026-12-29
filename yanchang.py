import pandas as pd
import numpy as np

# 定义补全数据的时间范围和间隔（与原始数据一致）
start_time = 85.13333  # 缺失区间起始时间（接原始数据85.08333h）
end_time = 829.21667  # 缺失区间结束时间（接原始数据829.26667h）
time_step = 0.05  # 时间间隔

# 生成时间序列（共14883组数据）
time_series = np.arange(start_time, end_time + time_step, time_step)
# 确保数据量准确（因浮点数精度问题，强制截取14883个数据点）
time_series = time_series[:14883]


# 定义组合预测模型：趋势项 + 周期波动项
def predict_pressure(t):
    # 1. 趋势项（线性上升）
    trend = 0.1095 * t + 529.18

    # 2. 周期项参数（随时间线性变化）
    delta_t = t - 85.08333  # 相对于初始段结束时间的偏移量
    period = 8.5 + 0.001344 * delta_t  # 周期从8.5h延长至9.5h
    amplitude = 30.4 - 0.01075 * delta_t  # 振幅从30.4kPa下降至22.4kPa
    phase = -np.pi / 2 + np.pi * delta_t / 744.18334  # 相位线性调整

    # 3. 周期波动项
    cycle = amplitude * np.sin(2 * np.pi * t / period + phase)

    # 总压力（确保压力为正数，符合物理意义）
    pressure = trend + cycle
    return max(pressure, 400)  # 下限保护，避免不合理负值


# 计算每个时间点的压力值
pressure_series = [predict_pressure(t) for t in time_series]

# 整理数据为DataFrame（格式与原始数据一致）
df_completed = pd.DataFrame({
    '时间/h': np.round(time_series, 5),  # 保留5位小数
    '压力/kPa': np.round(pressure_series, 1)  # 保留1位小数
})

# 保存为Excel文件
output_file = '中间段补全数据.xlsx'
df_completed.to_excel(output_file, index=False, engine='openpyxl')

print(f"数据生成完成！")
print(f"数据量：{len(df_completed)} 组")
print(f"时间范围：{df_completed['时间/h'].min()}h ~ {df_completed['时间/h'].max()}h")
print(f"压力范围：{df_completed['压力/kPa'].min()}kPa ~ {df_completed['压力/kPa'].max()}kPa")
print(f"文件已保存为：{output_file}")

# 显示前5行和后5行数据验证
print("\n前5行数据：")
print(df_completed.head())
print("\n后5行数据：")
print(df_completed.tail())