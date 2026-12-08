import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(8,3))

ops = [
    (1, 0, 4,  'tab:blue',   r"$\mathrm{O}_{1,1}$"),
    (2, 4, 2,  'tab:blue',   r"$\mathrm{O}_{1,2}$"),
    (3, 6, 1,  'tab:blue',   r"$\mathrm{O}_{1,3}$"),
    (2, 6, 7,  'tab:orange', r"$\mathrm{O}_{2,1}$"),
    (3, 13, 3, 'tab:orange', r"$\mathrm{O}_{2,2}$"),
    (1, 16, 2, 'tab:orange', r"$\mathrm{O}_{2,3}$"),
]

# 先画调度块
for y, start, dur, color, txt in ops:
    ax.barh(
        y, dur, left=start, height=0.6,
        color=color,
        edgecolor='none'
    )
    ax.text(
        start + dur/2, y,
        txt,
        ha='center', va='center',
        fontsize=12
    )

# ===== 添加 Cmax 竖线（自动计算）=====
cmax = max(start + dur for y, start, dur, color, txt in ops)
ax.axvline(cmax, color='red', linewidth=2)

# 标注位置：放在 y 轴中间那一行（这里是 2）
mid_y = 2
ax.text(
    cmax + 0.2, mid_y,
    rf"$C_{{max}}={cmax}$",
    rotation=90,
    va='center',
    ha='left',
    color='red',
    fontsize=11
)

# X轴刻度
ax.set_xlim(0, 20)
ax.set_xticks(range(2, 21, 2))

# Y轴
ax.set_yticks([1,2,3])
ax.set_yticklabels(['M1','M2','M3'])

# 网格
ax.grid(True, alpha=0.3)

plt.tight_layout()

# 保存为PDF
plt.savefig("schedule.pdf", bbox_inches="tight")
plt.close()
