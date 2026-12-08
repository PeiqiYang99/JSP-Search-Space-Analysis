# [EJOR curation 2026-12] path edit; see README.md
import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =========================
# 1. 读取 CSV
# =========================
# usage: python figure3_shortest_distance_boxplot.py [input_csv] [output_pdf]
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
csv_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(_REPO, "results", "average_shortest_path", "pairwise_distances_3j3m.csv")
df = pd.read_csv(csv_path)

# 列顺序
cols_order = [
    "job-ins", "job-swp", "job-rev",
    "ope-ins", "ope-swp", "ope-rev"
]

# 检查列是否存在
missing = set(cols_order) - set(df.columns)
if missing:
    raise ValueError(f"缺少列: {missing}")

# 提取数据
data = [
    pd.to_numeric(df[c], errors="coerce").dropna().values
    for c in cols_order
]

# =========================
# 2. 整体风格
# =========================
plt.style.use("default")

# =========================
# 3. 创建画布
# =========================
fig, ax = plt.subplots(figsize=(9, 4.5))
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

# =========================
# 4. 画 Boxplot
# =========================
bp = ax.boxplot(
    data,
    labels=cols_order,
    patch_artist=True,
    showfliers=True,

    # 中位数线 → 黑色
    medianprops=dict(color="black", linewidth=1.5),

    boxprops=dict(
        facecolor="white",
        edgecolor="black",
        linewidth=1.2
    ),
    whiskerprops=dict(
        color="black",
        linewidth=1.2
    ),
    capprops=dict(
        color="black",
        linewidth=1.2
    ),

    flierprops=dict(
        marker="o",
        markersize=3,
        markerfacecolor="white",
        markeredgecolor="black",
        markeredgewidth=0.8
    )
)

# Remove redundant overlapping outlier markers
for flier in bp["fliers"]:
    x_data = flier.get_xdata()
    y_data = flier.get_ydata()

    _, unique_indices = np.unique(
        y_data, return_index=True
    )

    flier.set_data(
        x_data[unique_indices],
        y_data[unique_indices]
    )

# =========================
# 5. 添加均值（三角形 → 橙色）
# =========================
means = [np.mean(d) for d in data]
x = np.arange(1, len(cols_order) + 1)

ax.scatter(
    x,
    means,
    marker="^",
    s=50,
    facecolor="orange",
    edgecolor="black",
    zorder=3
)

# =========================
# 6. 坐标轴设置
# =========================
ax.set_xlabel("Encoding-Neighborhood", fontsize=18, labelpad=12)
ax.set_ylabel("Shortest distance\nbetween two nodes", fontsize=18, labelpad=12)

ax.tick_params(axis="x", labelsize=16, rotation=45)
ax.tick_params(axis="y", labelsize=16, length=0)

ax.grid(True, axis="both", linestyle="-",
        linewidth=0.8, color="#d9d9d9", alpha=0.6)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_visible(False)

ax.tick_params(axis="both", length=0)

# =========================
# 6.1 删除重复绘制的离群点（新增）
# =========================

# 保存原始纵坐标范围和刻度
original_ylim = ax.get_ylim()
original_yticks = ax.get_yticks()

for name, flier in zip(cols_order, bp["fliers"]):
    x_data = flier.get_xdata()
    y_data = flier.get_ydata()

    _, unique_indices = np.unique(
        y_data, return_index=True
    )

    print(f"{name}: {len(y_data)} -> {len(unique_indices)}")

    flier.set_data(
        x_data[unique_indices],
        y_data[unique_indices]
    )

# 恢复原始纵坐标范围和刻度
ax.set_yticks(original_yticks)
ax.set_ylim(original_ylim)

# =========================
# 7. 导出 PDF
# =========================
output_file = sys.argv[2] if len(sys.argv) > 2 else "distances_boxplot3_optimized.pdf"

plt.tight_layout(pad=2.0)
plt.savefig(output_file, format="pdf", dpi=300, bbox_inches="tight")
plt.close()

print(f"PDF 已生成: {output_file}")