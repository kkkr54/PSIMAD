# Лабораторная работа
# Мониторинг приложения с использованием Prometheus и Grafana

Дата выполнения: 12 декабря 2026 года.

## Цель

Изучить pull-модель мониторинга, разработать Python-приложение с метриками Prometheus, подготовить многоконтейнерный стенд Docker Compose, настроить сбор метрик и визуализацию с помощью Grafana и PromQL.

## Условия выполнения и статус

Исходное задание: «домашнее_задание.docx», лабораторная работа «Мониторинг приложения с использованием Prometheus и Grafana».

Docker Desktop и WSL 2 установлены. Стенд собран и запущен командой `docker compose up -d --build`: все три сервиса находятся в состоянии Up. 

Работа Prometheus и Grafana проверена; снимки приведены ниже.

## Архитектура

Приложение предоставляет метрики через HTTP на порту 8000. Prometheus каждые 5 секунд запрашивает `/metrics`, сохраняет временные ряды и вычисляет PromQL-запросы. Grafana обращается к API Prometheus и показывает результаты.

```mermaid
flowchart LR
    P[Prometheus :9090] -->|HTTP GET /metrics каждые 5 с| A[Python app :8000]
    G[Grafana :3000] -->|PromQL через HTTP API| P
```

В Compose сервисы находятся в общей сети: Prometheus использует `app:8000`, Grafana — `http://prometheus:9090`. Именованные тома `prometheus-data` и `grafana-data` сохраняют данные после остановки контейнеров. В локальном эксперименте отдельные конфигурации используют 127.0.0.1; конфигурации Docker в проекте сохранены с именами сервисов.

## Метрики приложения

| Метрика | Тип | Назначение |
| --- | --- | --- |
| `lab_events_total` | Counter | Накопленное количество выполненных операций |
| `lab_temperature_celsius` | Gauge | Температура, ограниченная диапазоном 18–30 °C |
| `lab_load_percent` | Gauge | Моделируемая загрузка; после изменения 60–95% |
| `lab_operation_duration_seconds` | Histogram | Распределение времени операций; бакеты 0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5 с и +Inf |

Histogram предоставляет ряды `_bucket`, `_sum` и `_count`. Бакеты накопительные: каждый содержит число наблюдений не больше указанной границы. `+Inf` включает все наблюдения. Дополнительно библиотека экспортирует служебные метрики Python; их набор зависит от платформы.

Операция моделируется задержкой 0.01–0.3 с. Время измеряется `time.monotonic()`, затем Histogram получает наблюдение, Counter увеличивается на один. После обновления Gauge приложение делает паузу в одну секунду. Поэтому скорость событий ожидается около 0.8–1 события/с, а не строго 1 событие/с.

## Grafana и PromQL

Дашборд **Monitoring Lab** создаётся автоматически через provisioning. Источник данных имеет UID `prometheus`; панели обращаются к нему по UID. Интервал обновления — 5 секунд, диапазон — последние 15 минут.

| Панель | Визуализация | Запрос | Интерпретация |
| --- | --- | --- | --- |
| Текущая температура | Gauge, 18–30 °C | `lab_temperature_celsius` | Последняя температура |
| Смоделированная загрузка | Gauge, 0–100% | `lab_load_percent` | Последняя загрузка |
| Общее количество событий | Stat | `lab_events_total` | Накопленное число операций с момента запуска |
| Интенсивность генерации событий | Time series | `sum(rate(lab_events_total[1m]))` | Средняя скорость операций в секунду за минуту |
| Продолжительность операций · p95 | Time series, секунды | `histogram_quantile(0.95, sum by (le) (rate(lab_operation_duration_seconds_bucket[5m])))` | Оценка 95-го процентиля за 5 минут |
| Средняя продолжительность операции | Time series, секунды | `sum(rate(lab_operation_duration_seconds_sum[5m])) / sum(rate(lab_operation_duration_seconds_count[5m]))` | Суммарное время операций, делённое на их число за окно |

Последняя панель — дополнительная. Она показывает типичную среднюю длительность, а p95 помогает оценить более медленные операции. Эти значения характеризуют разные стороны распределения. p95 вычисляется интерполяцией внутри бакетов и является приближением. Окно `[5m]` задаётся запросом независимо от диапазона дашборда. До накопления хотя бы двух опросов `rate()` может не вернуть данные. При отсутствии операций среднее может быть неопределено; генератор постоянно создаёт операции.

Для дополнительной проверки доступны `lab_events_total`, `lab_temperature_celsius` и `increase(lab_events_total[5m])`. Последний запрос оценивает прирост числа событий за пять минут; из-за экстраполяции результат может быть дробным.

## Самостоятельное задание: изменение загрузки

В `app.py` изменено значение по умолчанию нижней границы `LAB_LOAD_MIN`: с 5 на 60. Верхняя граница осталась 95. Параметры также можно задать переменными среды. Проверяется условие `0 <= min <= max <= 100`.

В локальном эксперименте приложение запускалось сначала с `LAB_LOAD_MIN=5`, затем с `LAB_LOAD_MIN=60`. Для каждой фазы снято по 16 значений с интервалом примерно 2 секунды. Это сравнение процессов Windows; пересборка Docker в текущей среде не выполнялась.

| Фаза | Заданный диапазон | Наблюдаемый минимум | Наблюдаемый максимум |
| --- | --- | --- | --- |
| До изменения | 5–95% | 11.35% | 93.81% |
| После изменения | 60–95% | 66.01% | 92.41% |

Сохранённые значения согласуются с заданными диапазонами. Конечная выборка не обязана содержать точные границы случайной величины. Данные подтверждают изменение генерации; график до изменения в Grafana не был сохранён. Для воспроизведения в контейнере после редактирования выполнить `docker compose up -d --build app`. Перезапуск сбрасывает счётчик приложения; `rate()` обрабатывает сбросы Counter.

## Проверка работоспособности

Официальная утилита `promtool check config` подтвердила синтаксис `prometheus.yml`. Проверены синтаксис Python, структура YAML, наличие ровно трёх сервисов Compose, двух томов, шести панелей, диапазона Last 15 minutes и обновления 5s. Проверка структуры YAML не заменяет `docker compose config` и запуск контейнеров.

После запуска Docker Compose скрипт [scripts/verify.py](scripts/verify.py) получил метрики, проверил увеличение счётчика, состояние UP, результат каждого запроса, источник данных и число панелей в API Grafana. Все программные проверки завершились **PASS**.

Значения на момент контрольного опроса Docker-стенда:

| Панель | Значение |
| --- | ---: |
| Текущая температура | 21.3639 |
| Смоделированная загрузка | 71.0055 |
| Общее количество событий | 20.0000 |
| Интенсивность генерации событий | 0.2052 |
| Продолжительность операций · p95 | 0.2550 |
| Средняя продолжительность операции | 0.1196 |

Температура выражена в °C, загрузка — в %, интенсивность — в событиях/с, длительности — в секундах. Состояние источника Grafana: `OK`, сообщение `Successfully queried the Prometheus API.`. Значения сняты последовательными запросами, а не одним синхронным кадром.

Фактические данные: [метрики](evidence/metrics.txt), [цели Prometheus](evidence/targets.json), [результаты запросов](evidence/verification.json), [эксперимент](evidence/load-experiment.json), [проверка конфигурации](evidence/config-check.txt). Временные отметки JSON записаны в UTC. Описания метрик и результаты меняются во время работы приложения.

## Скриншоты

Команда `docker compose ps` показывает три запущенных контейнера; [вывод команды](evidence/docker-compose-ps.txt) также сохранён текстом.

![Вывод docker compose ps](screenshots/01-docker-compose-ps.png)

Те же контейнеры в Docker Desktop:

![Три контейнера](screenshots/01-docker-desktop.png)

![Метрики приложения](screenshots/02-app-metrics.jpg)

![Цель Prometheus UP](screenshots/03-prometheus-targets.jpg)

![Запрос температуры](screenshots/04-prometheus-query.jpg)

![Проверка источника данных](screenshots/05-grafana-datasource.jpg)

![Дашборд Grafana](screenshots/06-grafana-dashboard.jpg)

## Ответы на контрольные вопросы

1. **Что такое метрика и временной ряд?** Метрика — числовая характеристика системы. Временной ряд — последовательность значений с временными отметками, определяемая в Prometheus именем метрики и набором labels.
2. **Чем pull-модель отличается от push?** При pull Prometheus сам опрашивает известные HTTP-эндпоинты по расписанию. При push отправитель инициирует передачу показателей получателю. Pull позволяет непосредственно контролировать успешность каждого опроса.
3. **Чем Counter отличается от Gauge?** Counter накапливается и обычно только увеличивается, сбрасываясь при перезапуске процесса. Gauge отражает текущее состояние и может как увеличиваться, так и уменьшаться.
4. **Для чего нужен Histogram?** Для учёта распределения длительностей, размеров и других наблюдений. Он позволяет считать среднее, долю наблюдений до границы и приближённые процентили, в том числе с объединением бакетов нескольких экземпляров.
5. **Почему для счётчика используют rate()?** Накопленное значение зависит от времени запуска. `rate()` преобразует его в среднюю скорость роста в секунду и учитывает сбросы при перезапуске.
6. **Чем отличаются rate() и increase()?** `rate()` возвращает среднюю скорость в секунду за выбранное окно, а `increase()` — оценку полного прироста за это окно. Обе функции учитывают сбросы и экстраполируют результат к границам окна.
7. **Почему app:8000, а не localhost:8000?** Имя сервиса разрешается DNS общей сети Compose в адрес контейнера приложения. localhost внутри контейнера Prometheus указывает на сам Prometheus.
8. **Почему Grafana использует http://prometheus:9090?** Запросы к источнику выполняет сервер Grafana. В общей контейнерной сети имя prometheus указывает на нужный сервис, а localhost указывал бы на контейнер Grafana.
9. **Что означает UP?** Последний scrape цели выполнен успешно; служебная метрика `up` равна 1. Это подтверждает доступность и разбор ответа метрик, но не гарантирует корректность всей бизнес-логики приложения.
10. **Какие преимущества даёт Docker Compose?** Общая декларативная конфигурация сервисов, сети, портов, томов и зависимостей упрощает воспроизводимый запуск и остановку стенда одной командой. `depends_on` задаёт порядок запуска, но без healthcheck не гарантирует готовность сервиса.

## Вывод

Разработано приложение с Counter, двумя Gauge и Histogram. Подготовлены Dockerfile, Compose и конфигурация Prometheus, настроен автоматический импорт источника данных и шести панелей Grafana. В локальных процессах подтверждены сбор метрик, состояние UP, рост счётчика, корректное выполнение запросов и доступ Grafana к Prometheus. Эксперимент подтвердил изменение диапазона загрузки. Запуск Docker Compose и программная проверка успешно выполнены. Снимки интерфейсов и результаты проверок включены в отчёт; вывод docker compose ps сохранён текстом.

## Приложение: исходные файлы

Ниже приведено содержимое файлов проекта; полный JSON дашборда хранится в [grafana/dashboards/monitoring-lab.json](grafana/dashboards/monitoring-lab.json).

### app.py

```python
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
```

### requirements.txt

```text
prometheus-client==0.21.1
```

### Dockerfile

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 8000
CMD ["python", "-u", "app.py"]
```

### compose.yaml

```yaml
services:
  app:
    build: .
    ports:
      - "127.0.0.1:8000:8000"
    restart: unless-stopped
  prometheus:
    image: prom/prometheus:v3.0.1
    command:
      - --config.file=/etc/prometheus/prometheus.yml
      - --storage.tsdb.retention.time=1d
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus-data:/prometheus
    ports:
      - "127.0.0.1:9090:9090"
    depends_on:
      - app
    restart: unless-stopped
  grafana:
    image: grafana/grafana:11.3.0
    environment:
      GF_SECURITY_ADMIN_USER: admin
      GF_SECURITY_ADMIN_PASSWORD: admin
      GF_USERS_ALLOW_SIGN_UP: "false"
    volumes:
      - grafana-data:/var/lib/grafana
      - ./grafana/provisioning:/etc/grafana/provisioning:ro
      - ./grafana/dashboards:/var/lib/grafana/dashboards:ro
    ports:
      - "127.0.0.1:3000:3000"
    depends_on:
      - prometheus
    restart: unless-stopped
volumes:
  prometheus-data:
  grafana-data:
```

### prometheus.yml

```yaml
global:
  scrape_interval: 5s
  evaluation_interval: 15s
scrape_configs:
  - job_name: monitoring-lab-app
    static_configs:
      - targets: ['app:8000']
```

### grafana/provisioning/datasources/prometheus.yml

```yaml
apiVersion: 1
datasources:
  - name: Prometheus
    uid: prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: true
    jsonData:
      timeInterval: 5s
```

### grafana/provisioning/dashboards/default.yml

```yaml
apiVersion: 1
providers:
  - name: Monitoring Lab
    orgId: 1
    folder: Labs
    type: file
    disableDeletion: false
    editable: true
    options:
      path: /var/lib/grafana/dashboards
```
