"""Проверка работающего стенда без сторонних зависимостей: python scripts/verify.py."""
import base64
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def get(url, auth=False):
    # Явный IPv4 исключает ожидание IPv6 ::1 на стендах, привязанных к 127.0.0.1.
    url = url.replace('://localhost:', '://127.0.0.1:')
    headers = {}
    if auth:
        headers['Authorization'] = 'Basic ' + base64.b64encode(b'admin:admin').decode()
    with urlopen(Request(url, headers=headers), timeout=15) as response:
        return response.read().decode()


def query(expr):
    payload = json.loads(get('http://localhost:9090/api/v1/query?' + urlencode({'query': expr})))
    assert payload['status'] == 'success', payload
    result = payload['data']['result']
    assert result, f'Нет данных: {expr}; подождите 60 секунд после запуска'
    value = float(result[0]['value'][1])
    assert math.isfinite(value), (expr, value)
    return value


def main():
    evidence = ROOT / 'evidence'
    evidence.mkdir(exist_ok=True)
    raw = get('http://localhost:8000/metrics')
    for metric in ['lab_events_total', 'lab_temperature_celsius', 'lab_load_percent',
                   'lab_operation_duration_seconds_bucket']:
        assert metric in raw, metric
    (evidence/'metrics.txt').write_text(raw, encoding='utf-8')
    targets = json.loads(get('http://localhost:9090/api/v1/targets'))
    app_targets = [t for t in targets['data']['activeTargets']
                   if t['labels'].get('job') == 'monitoring-lab-app']
    assert len(app_targets) == 1 and app_targets[0]['health'] == 'up', app_targets
    (evidence/'targets.json').write_text(json.dumps(targets, ensure_ascii=False, indent=2), encoding='utf-8')
    dashboard = json.loads((ROOT/'grafana/dashboards/monitoring-lab.json').read_text(encoding='utf-8'))
    results = {p['title']: query(p['targets'][0]['expr']) for p in dashboard['panels']}
    assert 18 <= results['Текущая температура'] <= 30
    assert 60 <= results['Смоделированная загрузка'] <= 95
    assert results['Общее количество событий'] > 0
    first = query('lab_events_total')
    time.sleep(7)
    assert query('lab_events_total') > first, 'Счетчик не увеличивается'
    health = json.loads(get('http://localhost:3000/api/datasources/uid/prometheus/health', True))
    assert health['status'] == 'OK', health
    remote = json.loads(get('http://localhost:3000/api/dashboards/uid/monitoring-lab', True))
    assert len(remote['dashboard']['panels']) == 6
    summary = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
               'mode': 'Check evidence/README.md for deployment mode',
               'panels': results, 'datasource_health': health,
               'dashboard_panels': 6, 'checks': 'PASS'}
    (evidence/'verification.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
