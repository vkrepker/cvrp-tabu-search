"""
Модуль визуализации результатов экспериментов CVRP.
Создаёт 4 графика и сохраняет их в директорию results/.
"""

import os
import csv
import matplotlib
matplotlib.use("Agg")  # бэкенд без GUI — для серверного режима
import matplotlib.pyplot as plt


def load_results(csv_path: str = "results/results.csv") -> list[dict]:
    """Загружает результаты из CSV-файла."""
    results = []
    with open(csv_path, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Конвертируем числовые поля
            for key in ["n_customers", "n_vehicles", "capacity", "optimal",
                        "cw_cost", "found_best", "found_avg"]:
                if row[key] and row[key] != "None":
                    row[key] = int(float(row[key]))
            for key in ["cw_gap", "gap_best", "gap_avg", "time_avg"]:
                if row[key] and row[key] != "None":
                    row[key] = float(row[key])
                else:
                    row[key] = None
            results.append(row)
    return results


def plot_gap_vs_size(results: list[dict], output_dir: str = "results"):
    """График 1: Зависимость отклонения от размерности задачи."""
    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)

    colors = {"A": "#e74c3c", "B": "#3498db", "E": "#2ecc71"}
    labels = {"A": "Set A", "B": "Set B", "E": "Set E"}

    for set_name in ["A", "B", "E"]:
        data = [r for r in results if r["set"] == set_name and r["gap_best"] is not None]
        x = [r["n_customers"] for r in data]
        y = [r["gap_best"] for r in data]
        ax.scatter(x, y, c=colors[set_name], label=labels[set_name], alpha=0.7, s=50)

    ax.set_xlabel("Число клиентов", fontsize=12)
    ax.set_ylabel("Отклонение от оптимума (%)", fontsize=12)
    ax.set_title("Зависимость отклонения от размерности задачи", fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "gap_vs_size.png"))
    plt.close()
    print("Сохранён: gap_vs_size.png")


def plot_avg_gap_by_set(results: list[dict], output_dir: str = "results"):
    """График 2: Среднее отклонение по типам задач."""
    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)

    colors = ["#e74c3c", "#3498db", "#2ecc71"]
    set_names = ["A", "B", "E"]
    avg_gaps = []

    for set_name in set_names:
        data = [r for r in results if r["set"] == set_name and r["gap_best"] is not None]
        avg = sum(r["gap_best"] for r in data) / len(data) if data else 0
        avg_gaps.append(avg)

    bars = ax.bar([f"Set {s}" for s in set_names], avg_gaps, color=colors, width=0.5)

    # Подписи значений на столбиках
    for bar, val in zip(bars, avg_gaps):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
                f"{val:.2f}%", ha="center", va="bottom", fontsize=12, fontweight="bold")

    ax.set_ylabel("Среднее отклонение от оптимума (%)", fontsize=12)
    ax.set_title("Среднее отклонение по типам задач", fontsize=14)
    ax.grid(True, alpha=0.3, axis="y")

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "avg_gap_by_set.png"))
    plt.close()
    print("Сохранён: avg_gap_by_set.png")


def plot_time_vs_size(results: list[dict], output_dir: str = "results"):
    """График 3: Зависимость времени решения от размерности."""
    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)

    colors = {"A": "#e74c3c", "B": "#3498db", "E": "#2ecc71"}
    labels = {"A": "Set A", "B": "Set B", "E": "Set E"}

    for set_name in ["A", "B", "E"]:
        data = [r for r in results if r["set"] == set_name and r["time_avg"] is not None]
        x = [r["n_customers"] for r in data]
        y = [r["time_avg"] for r in data]
        ax.scatter(x, y, c=colors[set_name], label=labels[set_name], alpha=0.7, s=50)

    ax.set_xlabel("Число клиентов", fontsize=12)
    ax.set_ylabel("Среднее время решения (с)", fontsize=12)
    ax.set_title("Зависимость времени решения от размерности", fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "time_vs_size.png"))
    plt.close()
    print("Сохранён: time_vs_size.png")


def plot_cw_vs_ts(results: list[dict], output_dir: str = "results"):
    """График 4: Сравнение Clarke-Wright и Tabu Search."""
    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)

    set_names = ["A", "B", "E"]
    cw_gaps = []
    ts_gaps = []

    for set_name in set_names:
        data = [r for r in results if r["set"] == set_name
                and r["gap_best"] is not None and r["cw_gap"] is not None]
        cw_avg = sum(r["cw_gap"] for r in data) / len(data) if data else 0
        ts_avg = sum(r["gap_best"] for r in data) / len(data) if data else 0
        cw_gaps.append(cw_avg)
        ts_gaps.append(ts_avg)

    x = range(len(set_names))
    width = 0.3

    bars1 = ax.bar([i - width / 2 for i in x], cw_gaps, width, label="Clarke-Wright", color="#e74c3c", alpha=0.8)
    bars2 = ax.bar([i + width / 2 for i in x], ts_gaps, width, label="Tabu Search", color="#3498db", alpha=0.8)

    # Подписи
    for bar, val in zip(bars1, cw_gaps):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                f"{val:.1f}%", ha="center", va="bottom", fontsize=10)
    for bar, val in zip(bars2, ts_gaps):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                f"{val:.1f}%", ha="center", va="bottom", fontsize=10)

    ax.set_xticks(list(x))
    ax.set_xticklabels([f"Set {s}" for s in set_names])
    ax.set_ylabel("Среднее отклонение от оптимума (%)", fontsize=12)
    ax.set_title("Сравнение Clarke-Wright и Tabu Search", fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3, axis="y")

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "cw_vs_ts_gap.png"))
    plt.close()
    print("Сохранён: cw_vs_ts_gap.png")


def generate_all_plots(csv_path: str = "results/results.csv", output_dir: str = "results"):
    """Генерирует все 4 графика."""
    results = load_results(csv_path)
    print(f"Загружено {len(results)} результатов")

    plot_gap_vs_size(results, output_dir)
    plot_avg_gap_by_set(results, output_dir)
    plot_time_vs_size(results, output_dir)
    plot_cw_vs_ts(results, output_dir)

    print("Все графики сгенерированы!")


if __name__ == "__main__":
    generate_all_plots()
