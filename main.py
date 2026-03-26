"""
Главный модуль — запуск вычислительных экспериментов CVRP Tabu Search.

Использование:
    python main.py                      # Запуск на всех инстансах (3 прогона)
    python main.py --instance A-n32-k5  # Запуск на одном инстансе
    python main.py --tune               # Подбор параметров
"""

import argparse
import os
import sys

from src.experiments import run_all_experiments, run_single_instance, run_tuning
from src.visualization import generate_all_plots


def main():
    parser = argparse.ArgumentParser(description="CVRP Tabu Search — вычислительные эксперименты")

    parser.add_argument("--instance", type=str, default=None,
                        help="Имя инстанса для одиночного запуска (например, A-n32-k5)")
    parser.add_argument("--tune", action="store_true",
                        help="Режим подбора параметров")
    parser.add_argument("--n-runs", type=int, default=3,
                        help="Число прогонов для каждого инстанса (по умолчанию 3)")
    parser.add_argument("--tenure", type=int, default=10,
                        help="Tabu tenure (по умолчанию 10)")
    parser.add_argument("--max-iter", type=int, default=1000,
                        help="Max iterations without improvement (по умолчанию 1000)")
    parser.add_argument("--no-plots", action="store_true",
                        help="Не генерировать графики")

    args = parser.parse_args()

    instances_dir = "instances"
    results_dir = "results"

    if args.tune:
        # Режим подбора параметров
        run_tuning(instances_dir, n_runs=2)
        return

    if args.instance:
        # Одиночный запуск
        set_name = args.instance[0]
        filepath = os.path.join(instances_dir, set_name, f"{args.instance}.vrp")
        if not os.path.exists(filepath):
            print(f"Файл не найден: {filepath}")
            sys.exit(1)

        result = run_single_instance(
            filepath,
            n_runs=args.n_runs,
            tabu_tenure=args.tenure,
            max_iter_no_improve=args.max_iter,
            verbose=True,
        )
        print(f"\nРезультат для {args.instance}:")
        for k, v in result.items():
            print(f"  {k}: {v}")
        return

    # Полный запуск на всех инстансах
    results = run_all_experiments(
        instances_dir=instances_dir,
        n_runs=args.n_runs,
        tabu_tenure=args.tenure,
        max_iter_no_improve=args.max_iter,
        results_dir=results_dir,
    )

    # Генерируем графики
    if not args.no_plots:
        print("\nГенерация графиков...")
        generate_all_plots(
            csv_path=os.path.join(results_dir, "results.csv"),
            output_dir=results_dir,
        )


if __name__ == "__main__":
    main()
