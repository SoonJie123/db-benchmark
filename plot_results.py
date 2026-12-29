import os
import matplotlib.pyplot as plt
import pandas as pd

RESULTS_DIR = "results"
CHARTS_DIR = os.path.join(RESULTS_DIR, "charts")


def plot_crud_comparison(crud_df: pd.DataFrame) -> None:
    """Grouped bar chart with ± std error bars at 50,000 orders."""
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=300)
    x = list(range(len(crud_df)))
    width = 0.35

    bars1 = ax.bar(
        [i - width / 2 for i in x],
        crud_df["MySQL_Mean_ms"],
        width,
        yerr=crud_df["MySQL_Std_ms"],
        capsize=4,
        label="MySQL 8.0",
        color="#1f77b4",
    )
    bars2 = ax.bar(
        [i + width / 2 for i in x],
        crud_df["MongoDB_Mean_ms"],
        width,
        yerr=crud_df["MongoDB_Std_ms"],
        capsize=4,
        label="MongoDB 7.0",
        color="#2ca02c",
    )

    ax.set_title("CRUD Execution Time Comparison (50,000 Orders, Mean ± Std)", fontsize=11, fontweight="bold")
    ax.set_xlabel("CRUD Operation", fontsize=10)
    ax.set_ylabel("Execution Time (ms)", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(crud_df["Operation"])
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    for bars in (bars1, bars2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "fig1_crud_comparison.png"))
    plt.close()


def plot_scalability(scale_df: pd.DataFrame) -> None:
    """2x2 scalability line plots with ± std error bars."""
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.5), dpi=300)
    operations = ["INSERT", "SELECT", "UPDATE", "DELETE"]

    for ax, op in zip(axes.flat, operations):
        sub = scale_df[scale_df["Operation"] == op]
        ax.errorbar(
            sub["Dataset_Size"],
            sub["MySQL_Mean_ms"],
            yerr=sub["MySQL_Std_ms"],
            marker="o",
            capsize=3,
            linewidth=2,
            label="MySQL 8.0",
            color="#1f77b4",
        )
        ax.errorbar(
            sub["Dataset_Size"],
            sub["MongoDB_Mean_ms"],
            yerr=sub["MongoDB_Std_ms"],
            marker="s",
            capsize=3,
            linewidth=2,
            label="MongoDB 7.0",
            color="#2ca02c",
        )
        ax.set_title(f"{op} Scalability", fontsize=11, fontweight="bold")
        ax.set_xlabel("Dataset Size (Orders)", fontsize=9)
        ax.set_ylabel("Time (ms)", fontsize=9)
        ax.set_xticks(sub["Dataset_Size"])
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend(fontsize=8)

    fig.suptitle("Scalability Performance: MySQL vs. MongoDB (Mean ± Std)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "fig2_scalability_curves.png"))
    plt.close()


def plot_throughput_storage_index(crud_df: pd.DataFrame, extra_df: pd.DataFrame) -> None:
    """3-panel figure: (a) Throughput, (b) Storage Footprint, (c) Index Impact."""
    extras = extra_df.set_index("Metric")
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.0), dpi=300)

    # Panel (a): Throughput (records/sec) for INSERT, UPDATE, DELETE
    tput_df = crud_df[crud_df["Operation"].isin(["INSERT", "UPDATE", "DELETE"])]
    x = list(range(len(tput_df)))
    w = 0.35
    axes[0].bar([i - w / 2 for i in x], tput_df["MySQL_Throughput_rec_s"], w, label="MySQL 8.0", color="#1f77b4")
    axes[0].bar([i + w / 2 for i in x], tput_df["MongoDB_Throughput_rec_s"], w, label="MongoDB 7.0", color="#2ca02c")
    axes[0].set_title("(a) Throughput (50k Orders)", fontsize=10, fontweight="bold")
    axes[0].set_ylabel("Records / Second", fontsize=9)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(tput_df["Operation"])
    axes[0].grid(axis="y", linestyle="--", alpha=0.5)
    axes[0].legend(fontsize=8)

    # Panel (b): Stacked Storage Footprint (Data + Index MB)
    labels = ["MySQL 8.0", "MongoDB 7.0"]
    data_vals = [extras.loc["Data_Size_MB", "MySQL"], extras.loc["Data_Size_MB", "MongoDB"]]
    idx_vals = [extras.loc["Index_Size_MB", "MySQL"], extras.loc["Index_Size_MB", "MongoDB"]]
    axes[1].bar(labels, data_vals, width=0.45, label="Data Size (MB)", color="#4c72b0")
    axes[1].bar(labels, idx_vals, width=0.45, bottom=data_vals, label="Index Size (MB)", color="#dd8452")
    axes[1].set_title("(b) Storage Footprint (50k Orders)", fontsize=10, fontweight="bold")
    axes[1].set_ylabel("Disk Usage (MB)", fontsize=9)
    axes[1].grid(axis="y", linestyle="--", alpha=0.5)
    axes[1].legend(fontsize=8)

    # Panel (c): Indexed vs. Unindexed Range Query Latency
    q_labels = ["Unindexed", "Indexed"]
    my_q = [extras.loc["Unindexed_Range_Query_Mean_ms", "MySQL"], extras.loc["Indexed_Range_Query_Mean_ms", "MySQL"]]
    mo_q = [extras.loc["Unindexed_Range_Query_Mean_ms", "MongoDB"], extras.loc["Indexed_Range_Query_Mean_ms", "MongoDB"]]
    x2 = [0, 1]
    axes[2].bar([i - w / 2 for i in x2], my_q, w, label="MySQL 8.0", color="#1f77b4")
    axes[2].bar([i + w / 2 for i in x2], mo_q, w, label="MongoDB 7.0", color="#2ca02c")
    axes[2].set_title("(c) Range Query: Index Impact", fontsize=10, fontweight="bold")
    axes[2].set_ylabel("Latency (ms)", fontsize=9)
    axes[2].set_xticks(x2)
    axes[2].set_xticklabels(q_labels)
    axes[2].grid(axis="y", linestyle="--", alpha=0.5)
    axes[2].legend(fontsize=8)

    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "fig3_throughput_storage_index.png"))
    plt.close()


def main() -> None:
    os.makedirs(CHARTS_DIR, exist_ok=True)
    crud_df = pd.read_csv(os.path.join(RESULTS_DIR, "crud_results.csv"))
    scale_df = pd.read_csv(os.path.join(RESULTS_DIR, "scalability_results.csv"))
    extra_df = pd.read_csv(os.path.join(RESULTS_DIR, "storage_index_results.csv"))

    plot_crud_comparison(crud_df)
    plot_scalability(scale_df)
    plot_throughput_storage_index(crud_df, extra_df)
    print(f"All 3 IEEE charts saved to ./{CHARTS_DIR}/")


if __name__ == "__main__":
    main()
