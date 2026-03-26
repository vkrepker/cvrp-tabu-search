"""
Эвристика Clarke-Wright Savings для построения начального решения CVRP.
Параллельная версия — рассматриваем все пары клиентов одновременно.
"""

from src.solution import CVRPSolution


def clarke_wright_savings(instance: dict, dist_matrix: dict) -> CVRPSolution:
    """
    Строит начальное решение методом Clarke-Wright (параллельная версия).

    Алгоритм:
    1. Начальное решение: каждый клиент — отдельный маршрут (depot -> client -> depot).
    2. Для каждой пары клиентов (i, j) вычисляем savings:
       s(i,j) = dist(depot, i) + dist(depot, j) - dist(i, j)
    3. Сортируем пары по убыванию savings.
    4. Для каждой пары (i, j) в порядке убывания savings:
       - Если i — последний в каком-то маршруте, а j — первый в другом,
         и объединение не нарушает грузоподъёмность -> объединяем.
    """
    depot = instance["depot"]
    capacity = instance["capacity"]
    demands = instance["demands"]
    dimension = instance["dimension"]

    # Список всех клиентов (все узлы кроме депо)
    customers = [i for i in range(1, dimension + 1) if i != depot]

    # Шаг 1: каждый клиент — отдельный маршрут
    routes = [[c] for c in customers]

    # Для быстрого доступа: какой маршрут содержит клиента, и где он — на краю или нет
    # route_of[c] — индекс маршрута, в котором находится клиент c
    route_of = {}
    for idx, route in enumerate(routes):
        for c in route:
            route_of[c] = idx

    # Шаг 2: вычисляем savings для всех пар клиентов
    savings_list = []
    for i in range(len(customers)):
        ci = customers[i]
        for j in range(i + 1, len(customers)):
            cj = customers[j]
            s = dist_matrix[(depot, ci)] + dist_matrix[(depot, cj)] - dist_matrix[(ci, cj)]
            if s > 0:
                savings_list.append((s, ci, cj))

    # Шаг 3: сортируем по убыванию savings
    savings_list.sort(key=lambda x: -x[0])

    # Шаг 4: объединяем маршруты
    for s, ci, cj in savings_list:
        ri = route_of[ci]
        rj = route_of[cj]

        # Нельзя объединять маршрут сам с собой
        if ri == rj:
            continue

        route_i = routes[ri]
        route_j = routes[rj]

        # Если оба маршрута уже удалены (пустые) — пропускаем
        if not route_i or not route_j:
            continue

        # Проверяем, что ci — последний в своём маршруте, cj — первый в своём
        # Также проверяем обратный вариант: cj последний, ci первый
        merged = None

        if route_i[-1] == ci and route_j[0] == cj:
            # Объединяем: route_i + route_j
            total_demand = sum(demands[c] for c in route_i) + sum(demands[c] for c in route_j)
            if total_demand <= capacity:
                merged = route_i + route_j
                keep_idx, remove_idx = ri, rj

        elif route_j[-1] == cj and route_i[0] == ci:
            # Объединяем: route_j + route_i
            total_demand = sum(demands[c] for c in route_i) + sum(demands[c] for c in route_j)
            if total_demand <= capacity:
                merged = route_j + route_i
                keep_idx, remove_idx = rj, ri

        if merged is not None:
            routes[keep_idx] = merged
            routes[remove_idx] = []
            # Обновляем route_of для всех клиентов в объединённом маршруте
            for c in merged:
                route_of[c] = keep_idx

    # Убираем пустые маршруты
    final_routes = [r for r in routes if r]

    solution = CVRPSolution(final_routes, instance, dist_matrix)

    # Валидация — убеждаемся, что решение корректно
    is_valid, msg = solution.validate()
    if not is_valid:
        raise ValueError(f"Clarke-Wright выдал недопустимое решение: {msg}")

    return solution
