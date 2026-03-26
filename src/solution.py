"""
Представление и валидация решения задачи CVRP.
Решение — список маршрутов, каждый маршрут — список клиентов (без депо).
"""

import copy


class CVRPSolution:
    """
    Решение CVRP: список маршрутов, где каждый маршрут — список номеров клиентов.
    Депо НЕ включается в маршрут (подразумевается, что маршрут
    начинается и заканчивается в депо).

    Пример: routes = [[2, 5, 8], [3, 6, 9]] означает:
      Маршрут 1: depot -> 2 -> 5 -> 8 -> depot
      Маршрут 2: depot -> 3 -> 6 -> 9 -> depot
    """

    def __init__(self, routes: list[list[int]], instance: dict, dist_matrix: dict):
        self.routes = routes
        self.instance = instance
        self.dist_matrix = dist_matrix
        self.depot = instance["depot"]
        self.capacity = instance["capacity"]
        self.demands = instance["demands"]

    def copy(self) -> "CVRPSolution":
        """Создаёт глубокую копию решения."""
        return CVRPSolution(
            routes=copy.deepcopy(self.routes),
            instance=self.instance,
            dist_matrix=self.dist_matrix,
        )

    def route_distance(self, route: list[int]) -> int:
        """Длина одного маршрута: depot -> route[0] -> ... -> route[-1] -> depot."""
        if not route:
            return 0
        d = self.dist_matrix[(self.depot, route[0])]
        for i in range(len(route) - 1):
            d += self.dist_matrix[(route[i], route[i + 1])]
        d += self.dist_matrix[(route[-1], self.depot)]
        return d

    def route_demand(self, route: list[int]) -> int:
        """Суммарный спрос клиентов маршрута."""
        return sum(self.demands[c] for c in route)

    def total_distance(self) -> int:
        """Суммарная длина всех маршрутов (включая выезд из депо и возврат)."""
        return sum(self.route_distance(r) for r in self.routes)

    def validate(self) -> tuple[bool, str]:
        """
        Проверяет допустимость решения. Возвращает (True, "OK") или (False, причина).

        Проверки:
        1. Каждый клиент посещён ровно один раз.
        2. Ни один маршрут не превышает грузоподъёмность.
        3. Депо не фигурирует как клиент в маршрутах.
        4. Нет пустых маршрутов.
        """
        all_customers = []

        for idx, route in enumerate(self.routes):
            # Проверка 4: нет пустых маршрутов
            if not route:
                return False, f"Маршрут {idx} пустой"

            # Проверка 3: депо не в маршруте
            if self.depot in route:
                return False, f"Депо ({self.depot}) найдено в маршруте {idx}"

            # Проверка 2: грузоподъёмность
            demand = self.route_demand(route)
            if demand > self.capacity:
                return False, f"Маршрут {idx}: спрос {demand} > грузоподъёмность {self.capacity}"

            all_customers.extend(route)

        # Проверка 1: каждый клиент ровно один раз
        expected = set(range(1, self.instance["dimension"] + 1)) - {self.depot}
        visited = set(all_customers)

        if len(all_customers) != len(visited):
            # Есть дубликаты
            from collections import Counter
            counts = Counter(all_customers)
            dups = [c for c, cnt in counts.items() if cnt > 1]
            return False, f"Клиенты посещены более одного раза: {dups}"

        missing = expected - visited
        if missing:
            return False, f"Не посещены клиенты: {sorted(missing)}"

        extra = visited - expected
        if extra:
            return False, f"Лишние узлы в маршрутах: {sorted(extra)}"

        return True, "OK"
