"""
Скрипт для скачивания инстансов CVRP с сайта CVRPLIB.
Скачивает 63 инстанса из наборов A, B и E.
"""

import os
import time
import requests


# Маппинг: имя инстанса -> ID на сайте CVRPLIB
INSTANCES = {
    "A": {
        "A-n32-k5": 4, "A-n33-k5": 5, "A-n33-k6": 7, "A-n34-k5": 8,
        "A-n36-k5": 9, "A-n37-k5": 10, "A-n37-k6": 11, "A-n38-k5": 12,
        "A-n39-k5": 13, "A-n39-k6": 14, "A-n44-k6": 15, "A-n45-k6": 16,
        "A-n45-k7": 17, "A-n46-k7": 18, "A-n48-k7": 19, "A-n53-k7": 20,
        "A-n54-k7": 21, "A-n55-k9": 22, "A-n60-k9": 23, "A-n61-k9": 24,
        "A-n62-k8": 25, "A-n63-k9": 26, "A-n63-k10": 27, "A-n64-k9": 28,
        "A-n65-k9": 29, "A-n69-k9": 30, "A-n80-k10": 31,
    },
    "B": {
        "B-n31-k5": 6, "B-n34-k5": 32, "B-n35-k5": 33, "B-n38-k6": 34,
        "B-n39-k5": 35, "B-n41-k6": 36, "B-n43-k6": 37, "B-n44-k7": 38,
        "B-n45-k5": 39, "B-n45-k6": 40, "B-n50-k7": 41, "B-n50-k8": 42,
        "B-n51-k7": 43, "B-n52-k7": 44, "B-n56-k7": 45, "B-n57-k7": 46,
        "B-n57-k9": 47, "B-n63-k10": 48, "B-n64-k9": 49, "B-n66-k9": 50,
        "B-n67-k10": 51, "B-n68-k9": 52, "B-n78-k10": 53,
    },
    "E": {
        "E-n13-k4": 54, "E-n22-k4": 55, "E-n23-k3": 56, "E-n30-k3": 57,
        "E-n31-k7": 58, "E-n33-k4": 59, "E-n51-k5": 60, "E-n76-k7": 61,
        "E-n76-k8": 62, "E-n76-k10": 63, "E-n76-k14": 64,
        "E-n101-k8": 65, "E-n101-k14": 66,
    },
}

BASE_URL = "https://galgos.inf.puc-rio.br/cvrplib/en/download/instance/{id}"


def download_all(base_dir: str = "instances"):
    """Скачивает все инстансы CVRP с CVRPLIB."""
    total = sum(len(v) for v in INSTANCES.values())
    count = 0

    for set_name, instances in INSTANCES.items():
        set_dir = os.path.join(base_dir, set_name)
        os.makedirs(set_dir, exist_ok=True)

        for name, inst_id in instances.items():
            count += 1
            filepath = os.path.join(set_dir, f"{name}.vrp")

            # Пропускаем уже скачанные файлы
            if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                print(f"Уже есть: {name}.vrp ({count}/{total})")
                continue

            url = BASE_URL.format(id=inst_id)
            try:
                resp = requests.get(url, timeout=30)
                resp.raise_for_status()
                content = resp.text

                # Проверяем, что файл содержит одну из секций данных
                if "NODE_COORD_SECTION" not in content and "EDGE_WEIGHT_SECTION" not in content:
                    print(f"ОШИБКА: {name}.vrp не содержит данных ({count}/{total})")
                    continue

                with open(filepath, "w") as f:
                    f.write(content)

                print(f"Скачано: {name}.vrp ({count}/{total})")

            except Exception as e:
                print(f"ОШИБКА при скачивании {name}: {e} ({count}/{total})")

            # Задержка между запросами
            time.sleep(0.5)

    # Подсчёт скачанных файлов
    downloaded = 0
    for set_name in INSTANCES:
        set_dir = os.path.join(base_dir, set_name)
        if os.path.isdir(set_dir):
            downloaded += len([f for f in os.listdir(set_dir) if f.endswith(".vrp")])

    print(f"\nИтого скачано: {downloaded}/{total} файлов")
    return downloaded


if __name__ == "__main__":
    download_all()
