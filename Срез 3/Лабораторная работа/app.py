"""Учебный генератор метрик Prometheus."""
import logging
import os
import random
import time

from prometheus_client import Counter, Gauge, Histogram, start_http_server

EVENTS_TOTAL = Counter('lab_events_total', 'Общее количество событий')
TEMPERATURE = Gauge('lab_temperature_celsius', 'Температура в градусах Цельсия')
LOAD_PERCENT = Gauge('lab_load_percent', 'Смоделированная загрузка в процентах')
OPERATION_DURATION = Histogram(
    'lab_operation_duration_seconds', 'Продолжительность операции',
    buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5),
)


def main():
    # Самостоятельное задание: базовый диапазон 5–95% изменён на 60–95%.
    load_min = float(os.getenv('LAB_LOAD_MIN', '60'))
    load_max = float(os.getenv('LAB_LOAD_MAX', '95'))
    if not 0 <= load_min <= load_max <= 100:
        raise ValueError('Ожидается 0 <= LAB_LOAD_MIN <= LAB_LOAD_MAX <= 100')
    port = int(os.getenv('PORT', '8000'))
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    temperature = 22.0
    TEMPERATURE.set(temperature)
    LOAD_PERCENT.set(load_min)
    start_http_server(port)
    logging.info('Metrics: http://localhost:%s/metrics; load=%s..%s%%',
                 port, load_min, load_max)
    while True:
        started = time.monotonic()
        time.sleep(random.uniform(0.01, 0.3))
        OPERATION_DURATION.observe(time.monotonic() - started)
        EVENTS_TOTAL.inc()
        temperature = max(18.0, min(30.0, temperature + random.uniform(-0.5, 0.5)))
        TEMPERATURE.set(temperature)
        LOAD_PERCENT.set(random.uniform(load_min, load_max))
        time.sleep(1)


if __name__ == '__main__':
    main()
