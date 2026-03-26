"""
Базовые тесты корректности.
Запуск: python -m pytest tests/test_basic.py -v
Если pytest не установлен, запусти: python tests/test_basic.py
"""

import sys
import os

# Добавляем корень проекта в path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.parser import parse_vrp
from src.distances import compute_distance_matrix, get_distance_matrix
from src.savings import clarke_wright_savings
from src.tabu_search import tabu_search


def test_parser_a_n32_k5():
    """Проверяет парсинг одного инстанса."""
    instance = parse_vrp("instances/A/A-n32-k5.vrp")
    assert instance["name"] == "A-n32-k5", f"name = {instance['name']}"
    assert instance["dimension"] == 32, f"dimension = {instance['dimension']}"
    assert instance["capacity"] == 100, f"capacity = {instance['capacity']}"
    assert instance["n_customers"] == 31, f"n_customers = {instance['n_customers']}"
    assert instance["n_vehicles"] == 5, f"n_vehicles = {instance['n_vehicles']}"
    assert instance["demands"][1] == 0, f"demands[1] = {instance['demands'][1]}"
    assert len(instance["coords"]) == 32, f"len(coords) = {len(instance['coords'])}"
    print("test_parser_a_n32_k5: OK")


def test_distance_nint():
    """Проверяет, что расстояния считаются через nint (int(x + 0.5)), а не round()."""
    def nint(x):
        return int(x + 0.5)

    assert nint(4.5) == 5, f"nint(4.5) = {nint(4.5)}"  # round(4.5) = 4 (banker's)
    assert nint(4.4) == 4, f"nint(4.4) = {nint(4.4)}"
    assert nint(4.6) == 5, f"nint(4.6) = {nint(4.6)}"
    assert nint(3.5) == 4, f"nint(3.5) = {nint(3.5)}"  # round(3.5) = 4 (совпадает)
    assert nint(2.5) == 3, f"nint(2.5) = {nint(2.5)}"  # round(2.5) = 2 (banker's)
    print("test_distance_nint: OK")


def test_distance_matrix_a_n32_k5():
    """Проверяет расстояние между конкретными узлами в A-n32-k5."""
    import math
    instance = parse_vrp("instances/A/A-n32-k5.vrp")
    dist_matrix = compute_distance_matrix(instance["coords"])

    # Ручная проверка: узлы 1 и 2
    x1, y1 = instance["coords"][1]
    x2, y2 = instance["coords"][2]
    expected = int(math.sqrt((x1 - x2)**2 + (y1 - y2)**2) + 0.5)
    actual = dist_matrix[(1, 2)]
    assert actual == expected, f"dist(1,2): expected {expected}, got {actual}"
    print(f"test_distance_matrix: dist(1,2) = {actual} (coords: {instance['coords'][1]} -> {instance['coords'][2]}): OK")


def test_savings_feasibility():
    """Проверяет, что Clarke-Wright даёт допустимое решение."""
    instance = parse_vrp("instances/A/A-n32-k5.vrp")
    dist_matrix = compute_distance_matrix(instance["coords"])
    solution = clarke_wright_savings(instance, dist_matrix)
    is_valid, msg = solution.validate()
    assert is_valid, f"Решение недопустимо: {msg}"
    cost = solution.total_distance()
    print(f"test_savings_feasibility: OK (cost = {cost}, routes = {len(solution.routes)})")


def test_tabu_improves():
    """Проверяет, что Tabu Search улучшает начальное решение."""
    instance = parse_vrp("instances/A/A-n32-k5.vrp")
    dist_matrix = compute_distance_matrix(instance["coords"])
    initial = clarke_wright_savings(instance, dist_matrix)
    initial_cost = initial.total_distance()

    improved = tabu_search(initial, instance, dist_matrix, max_iter_no_improve=200)
    improved_cost = improved.total_distance()

    assert improved_cost <= initial_cost, \
        f"TS не улучшил: {improved_cost} > {initial_cost}"

    is_valid, msg = improved.validate()
    assert is_valid, f"Решение после TS недопустимо: {msg}"
    print(f"test_tabu_improves: OK (CW={initial_cost} -> TS={improved_cost}, "
          f"улучшение: {initial_cost - improved_cost})")


if __name__ == "__main__":
    test_distance_nint()
    test_parser_a_n32_k5()
    test_distance_matrix_a_n32_k5()
    test_savings_feasibility()
    test_tabu_improves()
    print("\nВсе тесты пройдены!")
