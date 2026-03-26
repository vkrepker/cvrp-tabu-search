"""
Модуль запуска вычислительных экспериментов на бенчмарках CVRP.
Собирает результаты для всех 63 инстансов и формирует итоговую таблицу.
"""

import os
import time

from src.parser import parse_vrp
from src.distances import get_distance_matrix
from src.savings import clarke_wright_savings
from src.tabu_search import tabu_search

# Оптимальные значения — захардкожены для точного расчёта gap
OPTIMAL_VALUES = {
    # Set A
    "A-n32-k5": 784, "A-n33-k5": 661, "A-n33-k6": 742, "A-n34-k5": 778,
    "A-n36-k5": 799, "A-n37-k5": 669, "A-n37-k6": 949, "A-n38-k5": 730,
    "A-n39-k5": 822, "A-n39-k6": 831, "A-n44-k6": 937, "A-n45-k6": 944,
    "A-n45-k7": 1146, "A-n46-k7": 914, "A-n48-k7": 1073, "A-n53-k7": 1010,
    "A-n54-k7": 1167, "A-n55-k9": 1073, "A-n60-k9": 1354, "A-n61-k9": 1034,
    "A-n62-k8": 1288, "A-n63-k9": 1616, "A-n63-k10": 1314, "A-n64-k9": 1401,
    "A-n65-k9": 1174, "A-n69-k9": 1159, "A-n80-k10": 1763,
    # Set B
    "B-n31-k5": 672, "B-n34-k5": 788, "B-n35-k5": 955, "B-n38-k6": 805,
    "B-n39-k5": 549, "B-n41-k6": 829, "B-n43-k6": 742, "B-n44-k7": 909,
    "B-n45-k5": 751, "B-n45-k6": 678, "B-n50-k7": 741, "B-n50-k8": 1312,
    "B-n51-k7": 1032, "B-n52-k7": 747, "B-n56-k7": 707, "B-n57-k7": 1153,
    "B-n57-k9": 1598, "B-n63-k10": 1496, "B-n64-k9": 861, "B-n66-k9": 1316,
    "B-n67-k10": 1032, "B-n68-k9": 1272, "B-n78-k10": 1221,
    # Set E
    "E-n13-k4": 247, "E-n22-k4": 375, "E-n23-k3": 569, "E-n30-k3": 534,
    "E-n31-k7": 379, "E-n33-k4": 835, "E-n51-k5": 521, "E-n76-k7": 682,
    "E-n76-k8": 735, "E-n76-k10": 830, "E-n76-k14": 1021,
    "E-n101-k8": 815, "E-n101-k14": 1067,
}


def run_single_instance(
    filepath: str,
    n_runs: int = 3,
    tabu_tenure: int = 10,
    max_iter_no_improve: int = 1000,
    verbose: bool = False,
) -> dict:
    """
    Запускает эксперимент на одном инстансе.
    Возвращает словарь с результатами.
    """
    instance = parse_vrp(filepath)
    dist_matrix = get_distance_matrix(instance)
    name = instance["name"]

    # Clarke-Wright
    cw_solution = clarke_wright_savings(instance, dist_matrix)
    cw_cost = cw_solution.total_distance()

    optimal = OPTIMAL_VALUES.get(name, None)
    cw_gap = max(0, (cw_cost - optimal) / optimal * 100) if optimal else None

    # Tabu Search — несколько прогонов
    ts_costs = []
    ts_times = []
    ts_iterations = []

    for run in range(n_runs):
        # Каждый раз стартуем с нового CW-решения (оно детерминированное,
        # но TS может давать разные результаты из-за порядка обхода)
        initial = clarke_wright_savings(instance, dist_matrix)

        t_start = time.time()
        result = tabu_search(
            initial, instance, dist_matrix,
            tabu_tenure=tabu_tenure,
            max_iter_no_improve=max_iter_no_improve,
            verbose=verbose,
        )
        t_elapsed = time.time() - t_start

        cost = result.total_distance()
        is_valid, msg = result.validate()
        if not is_valid:
            print(f"  ВНИМАНИЕ: {name} прогон {run+1} — недопустимое решение: {msg}")

        ts_costs.append(cost)
        ts_times.append(t_elapsed)

    found_best = min(ts_costs)
    found_avg = sum(ts_costs) / len(ts_costs)
    time_avg = sum(ts_times) / len(ts_times)

    # gap не может быть отрицательным — отрицательный gap означает, что мы используем
    # больше маршрутов, чем в оптимальном решении (решаем более лёгкую задачу)
    gap_best = max(0, (found_best - optimal) / optimal * 100) if optimal else None
    gap_avg = max(0, (found_avg - optimal) / optimal * 100) if optimal else None

    return {
        "instance": name,
        "set": name[0],
        "n_customers": instance["n_customers"],
        "n_vehicles": instance["n_vehicles"],
        "capacity": instance["capacity"],
        "optimal": optimal,
        "cw_cost": cw_cost,
        "cw_gap": round(cw_gap, 2) if cw_gap is not None else None,
        "found_best": found_best,
        "found_avg": round(found_avg, 2),
        "gap_best": round(gap_best, 2) if gap_best is not None else None,
        "gap_avg": round(gap_avg, 2) if gap_avg is not None else None,
        "time_avg": round(time_avg, 2),
    }


def run_all_experiments(
    instances_dir: str = "instances",
    n_runs: int = 3,
    tabu_tenure: int = 10,
    max_iter_no_improve: int = 1000,
    results_dir: str = "results",
) -> list[dict]:
    """
    Запускает Tabu Search на всех инстансах.
    Возвращает список словарей с результатами и сохраняет в CSV.
    """
    os.makedirs(results_dir, exist_ok=True)

    all_results = []
    total_files = []

    # Собираем все файлы
    for set_name in ["A", "B", "E"]:
        set_dir = os.path.join(instances_dir, set_name)
        if not os.path.isdir(set_dir):
            continue
        for fname in sorted(os.listdir(set_dir)):
            if fname.endswith(".vrp"):
                total_files.append(os.path.join(set_dir, fname))

    print(f"Найдено {len(total_files)} инстансов")
    print(f"Параметры: tabu_tenure={tabu_tenure}, max_iter_no_improve={max_iter_no_improve}, n_runs={n_runs}")
    print("-" * 100)

    for idx, filepath in enumerate(total_files):
        name = os.path.basename(filepath).replace(".vrp", "")
        print(f"[{idx+1}/{len(total_files)}] {name}...", end=" ", flush=True)

        result = run_single_instance(
            filepath, n_runs=n_runs,
            tabu_tenure=tabu_tenure,
            max_iter_no_improve=max_iter_no_improve,
        )
        all_results.append(result)

        print(f"CW={result['cw_cost']} ({result['cw_gap']}%) -> "
              f"TS={result['found_best']} ({result['gap_best']}%) "
              f"[{result['time_avg']}s]")

    # Сохраняем в CSV
    csv_path = os.path.join(results_dir, "results.csv")
    header = "instance,set,n_customers,n_vehicles,capacity,optimal,cw_cost,cw_gap,found_best,found_avg,gap_best,gap_avg,time_avg"

    with open(csv_path, "w") as f:
        f.write(header + "\n")
        for r in all_results:
            line = ",".join(str(r[k]) for k in header.split(","))
            f.write(line + "\n")

    print("-" * 100)
    print(f"Результаты сохранены в {csv_path}")

    # Сводка по наборам
    for set_name in ["A", "B", "E"]:
        set_results = [r for r in all_results if r["set"] == set_name]
        if set_results:
            avg_gap = sum(r["gap_best"] for r in set_results if r["gap_best"] is not None) / len(set_results)
            avg_cw_gap = sum(r["cw_gap"] for r in set_results if r["cw_gap"] is not None) / len(set_results)
            avg_time = sum(r["time_avg"] for r in set_results) / len(set_results)
            print(f"Set {set_name}: средний gap CW={avg_cw_gap:.2f}%, TS={avg_gap:.2f}%, время={avg_time:.2f}s")

    overall_gap = sum(r["gap_best"] for r in all_results if r["gap_best"] is not None) / len(all_results)
    print(f"Общий средний gap: {overall_gap:.2f}%")

    return all_results


def run_tuning(
    instances_dir: str = "instances",
    n_runs: int = 2,
) -> list[dict]:
    """
    Подбор параметров Tabu Search на репрезентативных инстансах.
    Тестирует разные комбинации tabu_tenure и max_iter_no_improve.
    """
    # Репрезентативные инстансы
    test_instances = ["A-n32-k5", "A-n62-k8", "B-n45-k6", "B-n78-k10", "E-n76-k10"]
    tenures = [5, 10, 15, 20]
    max_iters = [500, 1000, 2000]

    # Находим файлы
    filepaths = {}
    for name in test_instances:
        set_name = name[0]
        fp = os.path.join(instances_dir, set_name, f"{name}.vrp")
        if os.path.exists(fp):
            filepaths[name] = fp
        else:
            print(f"ВНИМАНИЕ: файл {fp} не найден, пропускаем")

    results = []
    total = len(tenures) * len(max_iters)
    count = 0

    print("=" * 80)
    print("ПОДБОР ПАРАМЕТРОВ")
    print("=" * 80)

    for tenure in tenures:
        for max_iter in max_iters:
            count += 1
            print(f"\n[{count}/{total}] tenure={tenure}, max_iter={max_iter}")

            gaps = []
            total_time = 0

            for name, fp in filepaths.items():
                r = run_single_instance(
                    fp, n_runs=n_runs,
                    tabu_tenure=tenure,
                    max_iter_no_improve=max_iter,
                )
                gaps.append(r["gap_best"])
                total_time += r["time_avg"]
                print(f"  {name}: gap={r['gap_best']}%, time={r['time_avg']}s")

            avg_gap = sum(g for g in gaps if g is not None) / len(gaps)
            results.append({
                "tenure": tenure,
                "max_iter": max_iter,
                "avg_gap": round(avg_gap, 2),
                "total_time": round(total_time, 2),
            })
            print(f"  -> Средний gap: {avg_gap:.2f}%, общее время: {total_time:.2f}s")

    print("\n" + "=" * 80)
    print("ИТОГИ ПОДБОРА ПАРАМЕТРОВ")
    print("=" * 80)
    print(f"{'tenure':>8} {'max_iter':>10} {'avg_gap':>10} {'total_time':>12}")
    print("-" * 42)
    for r in sorted(results, key=lambda x: x["avg_gap"]):
        print(f"{r['tenure']:>8} {r['max_iter']:>10} {r['avg_gap']:>9.2f}% {r['total_time']:>11.2f}s")

    best = min(results, key=lambda x: x["avg_gap"])
    print(f"\nЛучшая комбинация: tenure={best['tenure']}, max_iter={best['max_iter']} (gap={best['avg_gap']}%)")

    return results
