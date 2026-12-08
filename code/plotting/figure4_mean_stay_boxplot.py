# [EJOR curation 2026-12] path edit; see README.md
import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# 1) 读数据
# usage: python figure4_mean_stay_boxplot.py [input_csv] [output_pdf]
_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
IN_CSV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(_REPO, "results", "mean_stay_time", "generated", "generated_results_raw.csv")
OUT_PDF = sys.argv[2] if len(sys.argv) > 2 else "generated.pdf"
df = pd.read_csv(IN_CSV)

# 2) 方法列
col_map = [
    ("Job-ins", "Job-Ins"),
    ("Job-swp", "Job-Swap"),
    ("Job-rev", "Job-Rev"),
    ("Ope-ins", "Ope-Ins"),
    ("Ope-swp", "Ope-Swap"),
    ("Ope-rev", "Ope-Rev"),
]

labels = [x[0] for x in col_map]
cols = [x[1] for x in col_map]

# 3) 取数据
data = [pd.to_numeric(df[c], errors="coerce").dropna().values for c in cols]

# 4) 创建画布
fig, ax = plt.subplots(figsize=(8, 5))
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

# 5) 画 boxplot
bp = ax.boxplot(
    data,
    labels=labels,
    patch_artist=True,
    showfliers=True,

    medianprops=dict(color="black", linewidth=1.5),
    boxprops=dict(linewidth=1.2),
    whiskerprops=dict(linewidth=1.2),
    capprops=dict(linewidth=1.2),

    flierprops=dict(
        marker="o",
        markersize=3,
        markerfacecolor="white",
        markeredgecolor="black",
        markeredgewidth=0.8,
        alpha=1.0
    )
)

# 箱体：白色填充 + 黑色边框
for box in bp["boxes"]:
    box.set_facecolor("white")
    box.set_edgecolor("black")

# 6) 添加均值（三角形 → 橙色）
means = [np.mean(d) for d in data]
x = np.arange(1, len(labels) + 1)

print("各组合均值：")
for label, mean in zip(labels, means):
    print(f"{label}: {mean:.6f}")

ax.scatter(
    x,
    means,
    marker="^",
    s=50,
    facecolor="orange",
    edgecolor="black",
    zorder=3,
    label="Mean"
)

# 7) 坐标轴设置
ax.set_xlabel("Encoding-Neighborhood", fontsize=18)
ax.set_ylabel("Mean stay in one class", fontsize=18)

# 修改坐标轴刻度标签字体大小
ax.tick_params(axis="x", labelsize=16, rotation=45)
ax.tick_params(axis="y", labelsize=16, length=0)

# x轴和y轴都开淡淡的网格线
ax.grid(True, axis="both", linestyle="-", linewidth=0.8, color="#d9d9d9", alpha=0.6)

# 四周边框全部去掉
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_visible(False)

# 刻度线去掉
ax.tick_params(axis="both", length=0)

plt.tight_layout()
plt.savefig(OUT_PDF, format="pdf", dpi=300)
plt.show()