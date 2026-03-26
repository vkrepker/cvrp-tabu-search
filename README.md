# CVRP Tabu Search

Решение задачи маршрутизации транспорта (Capacitated Vehicle Routing Problem) методом Tabu Search.

## Структура проекта

```
cvrp_tabu_search/
├── src/
│   ├── parser.py          — парсер формата TSPLIB95
│   ├── distances.py       — матрица расстояний (EUC_2D и EXPLICIT)
│   ├── solution.py        — представление и валидация решения
│   ├── savings.py         — эвристика Clarke-Wright Savings
│   ├── tabu_search.py     — алгоритм Tabu Search
│   ├── experiments.py     — запуск экспериментов
│   └── visualization.py   — построение графиков
├── instances/             — бенчмарки CVRPLIB (63 инстанса)
├── results/               — результаты и графики
├── tests/                 — тесты
├── main.py                — точка входа
├── download_instances.py  — скачивание инстансов
├── EXPLANATION.md         — подробный разбор для защиты
└── requirements.txt       — зависимости
```

## Установка

```bash
pip install -r requirements.txt
```

## Скачивание инстансов

```bash
python download_instances.py
```

Скачивает 63 инстанса из наборов A (27), B (23), E (13) с сайта CVRPLIB.

## Запуск

```bash
# Все инстансы (3 прогона)
python main.py

# Один инстанс
python main.py --instance A-n32-k5

# Подбор параметров
python main.py --tune

# С кастомными параметрами
python main.py --tenure 15 --max-iter 2000 --n-runs 5
```

## Результаты

| Набор | Инстансов | Средний gap CW | Средний gap TS |
|-------|-----------|----------------|----------------|
| Set A | 27        | 5.42%          | 3.84%          |
| Set B | 23        | 4.33%          | 2.97%          |
| Set E | 13        | 9.93%          | 5.91%          |
| **Всего** | **63** | **6.30%**     | **3.95%**      |

Tabu Search улучшает начальное решение Clarke-Wright в среднем на 2.35 процентных пункта.

## Тесты

```bash
python -m pytest tests/test_basic.py -v
# или
python tests/test_basic.py
```
