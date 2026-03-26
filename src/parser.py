"""
Парсер файлов формата TSPLIB95 (.vrp) для задачи CVRP.
Поддерживает секции NODE_COORD_SECTION, DEMAND_SECTION, DEPOT_SECTION,
а также EDGE_WEIGHT_SECTION для инстансов с явной матрицей расстояний.
"""

import re
import os


def parse_vrp(filepath: str) -> dict:
    """
    Парсит файл формата TSPLIB95 (.vrp).

    Возвращает dict с полями:
    - name: str — имя инстанса (например, 'A-n32-k5')
    - dimension: int — количество узлов (включая депо)
    - capacity: int — грузоподъёмность транспорта
    - coords: dict[int, tuple[float, float]] — координаты {node_id: (x, y)} (может быть пустым)
    - demands: dict[int, int] — спрос {node_id: demand}
    - depot: int — номер узла-депо (обычно 1)
    - n_customers: int — число клиентов (dimension - 1)
    - n_vehicles: int — число транспортных средств (из имени файла)
    - edge_weight_type: str — тип расстояний ('EUC_2D' или 'EXPLICIT')
    - edge_weight_format: str — формат матрицы ('LOWER_ROW' и т.д.), если EXPLICIT
    - edge_weights_raw: list[int] — сырые данные матрицы расстояний (если EXPLICIT)
    """
    with open(filepath, "r") as f:
        lines = f.readlines()

    # Убираем пробелы и переносы строк
    lines = [line.strip() for line in lines]

    # Метаданные из заголовка
    name = ""
    dimension = 0
    capacity = 0
    edge_weight_type = "EUC_2D"
    edge_weight_format = ""

    coords = {}
    demands = {}
    depot = 1
    edge_weights_raw = []

    section = None  # текущая секция

    for line in lines:
        # Пропускаем пустые строки и EOF
        if not line or line == "EOF":
            continue

        # Определяем секцию
        if line.startswith("NODE_COORD_SECTION"):
            section = "coords"
            continue
        elif line.startswith("DEMAND_SECTION"):
            section = "demands"
            continue
        elif line.startswith("DEPOT_SECTION"):
            section = "depot"
            continue
        elif line.startswith("EDGE_WEIGHT_SECTION"):
            section = "edge_weights"
            continue
        elif line.startswith("DISPLAY_DATA_SECTION"):
            section = "display_data"
            continue

        # Парсим заголовочные поля (до секций)
        if ":" in line and section is None:
            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip()

            if key == "NAME":
                name = value
            elif key == "DIMENSION":
                dimension = int(value)
            elif key == "CAPACITY":
                capacity = int(value)
            elif key == "EDGE_WEIGHT_TYPE":
                edge_weight_type = value
            elif key == "EDGE_WEIGHT_FORMAT":
                edge_weight_format = value
            continue

        # Парсим данные секций
        if section == "coords":
            parts = line.split()
            if len(parts) >= 3:
                node_id = int(parts[0])
                x = float(parts[1])
                y = float(parts[2])
                coords[node_id] = (x, y)

        elif section == "demands":
            parts = line.split()
            if len(parts) >= 2:
                node_id = int(parts[0])
                demand = int(parts[1])
                demands[node_id] = demand

        elif section == "depot":
            try:
                val = int(line)
            except ValueError:
                continue
            if val == -1:
                section = None  # конец секции депо
            elif val > 0:
                depot = val

        elif section == "edge_weights":
            # Числа могут быть в несколько строк, через пробелы
            parts = line.split()
            for p in parts:
                try:
                    edge_weights_raw.append(int(p))
                except ValueError:
                    pass

        elif section == "display_data":
            # Пропускаем секцию display data
            pass

    # Извлекаем число транспортных средств из имени файла
    basename = os.path.basename(filepath).replace(".vrp", "")
    if not name:
        name = basename

    k_match = re.search(r"-k(\d+)", name)
    if not k_match:
        k_match = re.search(r"-k(\d+)", basename)
    n_vehicles = int(k_match.group(1)) if k_match else 0

    return {
        "name": name,
        "dimension": dimension,
        "capacity": capacity,
        "coords": coords,
        "demands": demands,
        "depot": depot,
        "n_customers": dimension - 1,
        "n_vehicles": n_vehicles,
        "edge_weight_type": edge_weight_type,
        "edge_weight_format": edge_weight_format,
        "edge_weights_raw": edge_weights_raw,
    }
