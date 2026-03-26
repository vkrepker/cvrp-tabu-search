"""
Вычисление матрицы расстояний для задачи CVRP.
Поддерживает два режима:
1. EUC_2D — евклидово расстояние с округлением nint() (стандарт TSPLIB).
2. EXPLICIT — матрица задана явно в файле (формат LOWER_ROW).
"""

import math


def compute_distance_matrix(coords: dict[int, tuple[float, float]]) -> dict[tuple[int, int], int]:
    """
    Считает евклидово расстояние между всеми парами узлов.

    Округление: int(x + 0.5) — стандартная конвенция nint() для EUC_2D в TSPLIB.
    dist(i,j) = int(sqrt((xi - xj)^2 + (yi - yj)^2) + 0.5)

    ВНИМАНИЕ: НЕ round() (Python banker's rounding), НЕ math.floor(), НЕ math.ceil().
    Используем именно int(x + 0.5) — это эквивалент TSPLIB nint().
    """
    nodes = list(coords.keys())
    dist = {}

    for i in range(len(nodes)):
        ni = nodes[i]
        xi, yi = coords[ni]
        dist[(ni, ni)] = 0

        for j in range(i + 1, len(nodes)):
            nj = nodes[j]
            xj, yj = coords[nj]

            d = math.sqrt((xi - xj) ** 2 + (yi - yj) ** 2)
            d_int = int(d + 0.5)  # nint — НЕ round()!

            dist[(ni, nj)] = d_int
            dist[(nj, ni)] = d_int

    return dist


def parse_explicit_distance_matrix(instance: dict) -> dict[tuple[int, int], int]:
    """
    Восстанавливает матрицу расстояний из EXPLICIT формата (LOWER_ROW).

    LOWER_ROW: элементы нижнего треугольника матрицы (без диагонали), по строкам.
    Для матрицы n×n: строка i (начиная с 0) содержит i элементов: d(i,0), d(i,1), ..., d(i,i-1).
    """
    dimension = instance["dimension"]
    raw = instance["edge_weights_raw"]
    fmt = instance.get("edge_weight_format", "LOWER_ROW")

    dist = {}
    nodes = list(range(1, dimension + 1))

    # Диагональ — нули
    for n in nodes:
        dist[(n, n)] = 0

    if fmt == "LOWER_ROW":
        idx = 0
        for i in range(1, dimension):
            for j in range(i):
                # i и j — индексы с 0, узлы нумеруются с 1
                ni = nodes[i]
                nj = nodes[j]
                dist[(ni, nj)] = raw[idx]
                dist[(nj, ni)] = raw[idx]
                idx += 1
    else:
        raise ValueError(f"Неподдерживаемый формат матрицы: {fmt}")

    return dist


def get_distance_matrix(instance: dict) -> dict[tuple[int, int], int]:
    """
    Универсальная функция: возвращает матрицу расстояний для любого типа инстанса.
    Автоматически выбирает способ вычисления (EUC_2D или EXPLICIT).
    """
    if instance.get("edge_weight_type") == "EXPLICIT" and instance.get("edge_weights_raw"):
        return parse_explicit_distance_matrix(instance)
    else:
        return compute_distance_matrix(instance["coords"])
