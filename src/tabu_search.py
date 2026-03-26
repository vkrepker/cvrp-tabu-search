"""
Реализация алгоритма Tabu Search для задачи CVRP.

Используются три типа окрестностей:
1. Relocate — перемещение клиента из одного маршрута в другой.
2. Swap — обмен клиентами между двумя маршрутами.
3. 2-opt — разворот сегмента внутри одного маршрута.
"""

from src.solution import CVRPSolution


def _relocate_delta(
    solution: CVRPSolution,
    r1_idx: int, pos1: int,
    r2_idx: int, pos2: int,
) -> int:
    """
    Вычисляет изменение стоимости при перемещении клиента из позиции pos1
    маршрута r1 в позицию pos2 маршрута r2 (вставка ПЕРЕД pos2).

    Возвращает delta — разницу стоимости (отрицательная = улучшение).
    """
    dist = solution.dist_matrix
    depot = solution.depot
    route1 = solution.routes[r1_idx]
    route2 = solution.routes[r2_idx]

    c = route1[pos1]  # перемещаемый клиент

    # Удаление c из route1: prev_c -> c -> next_c  =>  prev_c -> next_c
    prev_c = route1[pos1 - 1] if pos1 > 0 else depot
    next_c = route1[pos1 + 1] if pos1 < len(route1) - 1 else depot
    delta_remove = -dist[(prev_c, c)] - dist[(c, next_c)] + dist[(prev_c, next_c)]

    # Вставка c в route2 перед позицией pos2: node_a -> node_b  =>  node_a -> c -> node_b
    node_a = route2[pos2 - 1] if pos2 > 0 else depot
    node_b = route2[pos2] if pos2 < len(route2) else depot
    delta_insert = -dist[(node_a, node_b)] + dist[(node_a, c)] + dist[(c, node_b)]

    return delta_remove + delta_insert


def _swap_delta(
    solution: CVRPSolution,
    r1_idx: int, pos1: int,
    r2_idx: int, pos2: int,
) -> int:
    """
    Вычисляет изменение стоимости при обмене клиентов на позициях
    pos1 (маршрут r1) и pos2 (маршрут r2).
    """
    dist = solution.dist_matrix
    depot = solution.depot
    route1 = solution.routes[r1_idx]
    route2 = solution.routes[r2_idx]

    c1 = route1[pos1]
    c2 = route2[pos2]

    # Соседи c1 в route1
    prev1 = route1[pos1 - 1] if pos1 > 0 else depot
    next1 = route1[pos1 + 1] if pos1 < len(route1) - 1 else depot

    # Соседи c2 в route2
    prev2 = route2[pos2 - 1] if pos2 > 0 else depot
    next2 = route2[pos2 + 1] if pos2 < len(route2) - 1 else depot

    # Удаляем c1, вставляем c2 на его место в route1
    delta1 = (-dist[(prev1, c1)] - dist[(c1, next1)]
              + dist[(prev1, c2)] + dist[(c2, next1)])

    # Удаляем c2, вставляем c1 на его место в route2
    delta2 = (-dist[(prev2, c2)] - dist[(c2, next2)]
              + dist[(prev2, c1)] + dist[(c1, next2)])

    return delta1 + delta2


def _two_opt_delta(
    solution: CVRPSolution,
    r_idx: int, i: int, j: int,
) -> int:
    """
    Вычисляет изменение стоимости при развороте сегмента [i..j]
    внутри маршрута r_idx.

    Разворот: ... -> prev_i -> route[i] -> ... -> route[j] -> next_j -> ...
           => ... -> prev_i -> route[j] -> ... -> route[i] -> next_j -> ...
    """
    dist = solution.dist_matrix
    depot = solution.depot
    route = solution.routes[r_idx]

    node_i = route[i]
    node_j = route[j]
    prev_i = route[i - 1] if i > 0 else depot
    next_j = route[j + 1] if j < len(route) - 1 else depot

    delta = (-dist[(prev_i, node_i)] - dist[(node_j, next_j)]
             + dist[(prev_i, node_j)] + dist[(node_i, next_j)])

    return delta


def tabu_search(
    initial_solution: CVRPSolution,
    instance: dict,
    dist_matrix: dict,
    tabu_tenure: int = 10,
    max_iter_no_improve: int = 1000,
    verbose: bool = False,
) -> CVRPSolution:
    """
    Tabu Search для CVRP.

    Параметры:
    - tabu_tenure: сколько итераций ход остаётся в списке запретов.
    - max_iter_no_improve: после скольких итераций без улучшения best — остановка.

    Окрестности (проверяются на каждой итерации):
    1. Relocate: переместить клиента из маршрута r1 в лучшую позицию маршрута r2.
    2. Swap: обменять клиентов между разными маршрутами.
    3. 2-opt: внутри одного маршрута развернуть сегмент.

    Tabu-список хранит пары (customer, route_index) — запрещает возвращать клиента
    в маршрут, из которого он был перемещён.
    Aspiration: если запрещённый ход даёт решение лучше best_cost — разрешается.
    """
    current = initial_solution.copy()
    best = current.copy()
    best_cost = best.total_distance()
    current_cost = best_cost

    # Tabu-список: {(customer, route_index): expiry_iteration}
    tabu_list = {}

    iteration = 0
    no_improve = 0
    total_iterations = 0

    capacity = instance["capacity"]
    demands = instance["demands"]

    # Предвычисляем спросы маршрутов для текущего решения
    route_demands = [current.route_demand(r) for r in current.routes]

    while no_improve < max_iter_no_improve:
        iteration += 1
        total_iterations += 1

        best_move = None  # (delta, move_type, move_params)
        best_delta = float("inf")

        n_routes = len(current.routes)

        # --- Relocate: перемещение клиента между маршрутами ---
        for r1 in range(n_routes):
            route1 = current.routes[r1]
            for pos1 in range(len(route1)):
                c = route1[pos1]
                c_demand = demands[c]

                for r2 in range(n_routes):
                    if r1 == r2:
                        continue

                    # Проверка грузоподъёмности
                    if route_demands[r2] + c_demand > capacity:
                        continue

                    # Пробуем все позиции вставки в r2
                    for pos2 in range(len(current.routes[r2]) + 1):
                        delta = _relocate_delta(current, r1, pos1, r2, pos2)

                        # Проверка tabu
                        is_tabu = (c, r2) in tabu_list and tabu_list[(c, r2)] > iteration

                        # Aspiration: если ход даёт лучше глобального лучшего — разрешаем
                        if is_tabu and current_cost + delta >= best_cost:
                            continue

                        if delta < best_delta:
                            best_delta = delta
                            best_move = ("relocate", r1, pos1, r2, pos2, c)

        # --- Swap: обмен клиентами между маршрутами ---
        for r1 in range(n_routes):
            route1 = current.routes[r1]
            for pos1 in range(len(route1)):
                c1 = route1[pos1]
                d1 = demands[c1]

                for r2 in range(r1 + 1, n_routes):
                    route2 = current.routes[r2]
                    for pos2 in range(len(route2)):
                        c2 = route2[pos2]
                        d2 = demands[c2]

                        # Проверка грузоподъёмности после обмена
                        if route_demands[r1] - d1 + d2 > capacity:
                            continue
                        if route_demands[r2] - d2 + d1 > capacity:
                            continue

                        delta = _swap_delta(current, r1, pos1, r2, pos2)

                        # Проверка tabu (оба клиента перемещаются)
                        is_tabu1 = (c1, r2) in tabu_list and tabu_list[(c1, r2)] > iteration
                        is_tabu2 = (c2, r1) in tabu_list and tabu_list[(c2, r1)] > iteration
                        is_tabu = is_tabu1 or is_tabu2

                        if is_tabu and current_cost + delta >= best_cost:
                            continue

                        if delta < best_delta:
                            best_delta = delta
                            best_move = ("swap", r1, pos1, r2, pos2, c1, c2)

        # --- 2-opt: разворот сегмента внутри маршрута ---
        for r in range(n_routes):
            route = current.routes[r]
            if len(route) < 2:
                continue
            for i in range(len(route) - 1):
                for j in range(i + 1, len(route)):
                    delta = _two_opt_delta(current, r, i, j)

                    # 2-opt — внутримаршрутный, tabu не применяем
                    # (нет перемещения клиента между маршрутами)
                    if delta < best_delta:
                        best_delta = delta
                        best_move = ("2opt", r, i, j)

        # Если не нашли ни одного хода — стоп
        if best_move is None:
            break

        # Применяем лучший ход
        move_type = best_move[0]

        if move_type == "relocate":
            _, r1, pos1, r2, pos2, c = best_move
            # Удаляем клиента из r1
            current.routes[r1].pop(pos1)
            route_demands[r1] -= demands[c]

            # Корректируем pos2, если r1 < r2 и удаление сдвинуло что-то
            # (маршруты разные, так что позиция в r2 не меняется)

            # Вставляем клиента в r2
            current.routes[r2].insert(pos2, c)
            route_demands[r2] += demands[c]

            # Обновляем tabu: запрещаем возвращать c в маршрут r1
            tabu_list[(c, r1)] = iteration + tabu_tenure

            # Удаляем пустой маршрут
            if not current.routes[r1]:
                current.routes.pop(r1)
                route_demands.pop(r1)

        elif move_type == "swap":
            _, r1, pos1, r2, pos2, c1, c2 = best_move
            # Обмениваем клиентов
            current.routes[r1][pos1] = c2
            current.routes[r2][pos2] = c1

            route_demands[r1] = route_demands[r1] - demands[c1] + demands[c2]
            route_demands[r2] = route_demands[r2] - demands[c2] + demands[c1]

            # Tabu: запрещаем возвращать c1 в r1 и c2 в r2
            tabu_list[(c1, r1)] = iteration + tabu_tenure
            tabu_list[(c2, r2)] = iteration + tabu_tenure

        elif move_type == "2opt":
            _, r, i, j = best_move
            # Разворачиваем сегмент [i..j]
            current.routes[r][i:j + 1] = current.routes[r][i:j + 1][::-1]

        # Обновляем текущую стоимость
        current_cost += best_delta

        # Обновляем лучшее решение
        if current_cost < best_cost:
            best = current.copy()
            best_cost = current_cost
            no_improve = 0
        else:
            no_improve += 1

        if verbose and iteration % 100 == 0:
            print(f"  Итерация {iteration}: текущая = {current_cost}, лучшая = {best_cost}")

    if verbose:
        print(f"  Tabu Search завершён за {total_iterations} итераций, лучшая стоимость = {best_cost}")

    return best
