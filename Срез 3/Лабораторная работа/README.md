# Мониторинг приложения с Prometheus и Grafana

Лабораторная работа: Python-приложение с четырьмя метриками, три сервиса Docker Compose, Prometheus и автоматически создаваемый дашборд Grafana из шести панелей.

**Статус проверки:** образ собран, три контейнера запущены; сбор метрик, запросы и Grafana проверены. Снимки находятся в `screenshots/`, вывод `docker compose ps` — в `evidence/`.

## Запуск в Docker

Нужны Docker Engine / Docker Desktop с поддержкой Linux-контейнеров и Docker Compose v2.

```shell
docker --version
docker compose version
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

Открыть:

| Компонент | Адрес |
| --- | --- |
| Метрики | http://localhost:8000/metrics |
| Prometheus Targets | http://localhost:9090/targets |
| Prometheus запросы | http://localhost:9090/query |
| Grafana | http://localhost:3000 |
| Дашборд | http://localhost:3000/d/monitoring-lab |

Grafana: логин `admin`, пароль `admin` — учебные данные из задания. Порты опубликованы только на 127.0.0.1. При первом входе можно пропустить смену пароля. Источник Prometheus и дашборд **Monitoring Lab** в папке **Labs** появятся автоматически. Диапазон — последние 15 минут, обновление — 5 секунд. Подождите 60 секунд для накопления данных `rate()`; для более длинной истории — 5 минут.

В Grafana открыть Connections → Data sources → Prometheus → Save & test. В контейнерной конфигурации URL источника — `http://prometheus:9090`.

## Состав проекта

```text
monitoring-lab/
  app.py
  requirements.txt
  Dockerfile
  compose.yaml
  prometheus.yml
  grafana/
    dashboards/monitoring-lab.json
    provisioning/datasources/prometheus.yml
    provisioning/dashboards/default.yml
  scripts/verify.py
  scripts/collect-docker.ps1
  evidence/
  screenshots/
  REPORT.md
```

## Проверка и скриншоты

После запуска можно выполнить `python scripts/verify.py` (Python 3.10+; сторонние библиотеки не нужны). Скрипт проверяет метрики, рост счётчика, состояние UP, все шесть PromQL-запросов, доступность источника Grafana и число панелей. Результаты записываются в `evidence/`. Проверка ожидает финальный диапазон загрузки 60–95%.

На Windows команда `powershell -File scripts/collect-docker.ps1` запускает стенд и сохраняет вывод `docker compose ps`. Снимки работы стенда находятся в папке `screenshots/` и включены в отчёт.

## Самостоятельное задание

В `app.py` базовый диапазон загрузки 5–95% заменён на 60–95%. Для воспроизведения исходного режима можно временно поменять значение по умолчанию `LAB_LOAD_MIN` с `60` на `5`, затем выполнить:

```shell
docker compose up -d --build app
```

Дать стенду поработать минуту, вернуть `60` и снова выполнить эту команду. В панели загрузки нижняя граница наблюдаемых значений должна подняться до 60%. Перезапуск сбросит Counter приложения; `rate()` учитывает сбросы. Дополнительная шестая панель показывает среднее время операции за окно 5 минут.

## Публикация на GitHub

Загрузить содержимое **этой папки** в репозиторий. README и отчёт уже используют относительные ссылки. Переносимые программы, виртуальные окружения и рабочие базы данных добавлять не нужно. Снимки, включая вывод docker compose ps в терминале, включены в отчёт.

## Остановка

```shell
docker compose down
```

Тома сохраняют историю Prometheus и настройки Grafana. `docker compose down -v` дополнительно удаляет данные томов; используйте только если они больше не нужны. JSON дашборда остаётся в проекте.
