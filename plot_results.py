import os
import matplotlib.pyplot as plt
import pandas as pd

RESULTS_DIR = "results"
CHARTS_DIR = os.path.join(RESULTS_DIR, "charts")


def plot_crud_comparison(crud_df: pd.DataFrame) -> None:
    """Plot grouped bar chart comparing MySQL vs MongoDB CRUD times at 50k records."""
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=300)
    x = range(len(crud_df))
    width = 0.35

    bars1 = ax.bar([i - width / 2 for i in x], crud_df["MySQL_ms"], width, label="MySQL", color="#1f77b4")
    bars2 = ax.bar([i + width / 2 for i in x], crud_df["MongoDB_ms"], width, label="MongoDB", color="#2ca02c")

    ax.set_title("CRUD Execution Time Comparison (50,000 Orders)", fontsize=12, fontweight="bold")
    ax.set_xlabel("CRUD Operation", fontsize=10)
    ax.set_ylabel("Execution Time (ms)", fontsize=10)
    ax.set_xticks(list(x))
    ax.set_xticklabels(crud_df["Operation"])
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    for bars in (bars1, bars2):
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "fig1_crud_comparison.png"))
    plt.close()


def plot_scalability(scale_df: pd.DataFrame) -> None:
    """Plot 2x2 line charts showing scalability across 1k, 10k, and 50k records."""
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.5), dpi=300)
    operations = ["INSERT", "SELECT", "UPDATE", "DELETE"]

    for ax, op in zip(axes.flat, operations):
        sub = scale_df[scale_df["Operation"] == op]
        ax.plot(sub["Dataset_Size"], sub["MySQL_ms"], marker="o", linewidth=2, label="MySQL", color="#1f77b4")
        ax.plot(sub["Dataset_Size"], sub["MongoDB_ms"], marker="s", linewidth=2, label="MongoDB", color="#2ca02c")
        ax.set_title(f"{op} Scalability", fontsize=11, fontweight="bold")
        ax.set_xlabel("Dataset Size (Orders)", fontsize=9)
        ax.set_ylabel("Time (ms)", fontsize=9)
        ax.set_xticks(sub["Dataset_Size"])
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend(fontsize=8)

    fig.suptitle("Scalability Performance: MySQL vs. MongoDB", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "fig2_scalability_curves.png"))
    plt.close()


def main() -> None:
    os.makedirs(CHARTS_DIR, exist_ok=True)
    crud_df = pd.read_csv(os.path.join(RESULTS_DIR, "crud_results.csv"))
    scale_df = pd.read_csv(os.path.join(RESULTS_DIR, "scalability_results.csv"))

    plot_crud_comparison(crud_df)
    plot_scalability(scale_df)
    print(f"Charts successfully saved to ./{CHARTS_DIR}/")


if __name__ == "__main__":
    main()
