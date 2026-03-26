# Config Service

Сервис управления конфигурациями для распределённых сервисов.
Twisted + PostgreSQL + Docker.

## Запуск

```bash
docker-compose up --build
```

Сервис доступен на `http://localhost:8080`.

## API

### POST /config/{service}
Загрузить конфигурацию (YAML).

```bash
curl -X POST http://localhost:8080/config/my_service \
  -H "Content-Type: text/yaml" \
  -d '
version: 1
database:
  host: db.local
  port: 5432
features:
  enable_auth: true
'
```

### GET /config/{service}
Получить актуальную конфигурацию. `?version=N` — конкретная версия, `?template=1&user=Alice` — Jinja2-подстановка.

```bash
curl http://localhost:8080/config/my_service
curl "http://localhost:8080/config/my_service?version=1"
curl "http://localhost:8080/config/my_service?template=1&user=Alice"
```

### GET /config/{service}/history
Список версий.

```bash
curl http://localhost:8080/config/my_service/history
```

## Тесты

```bash
pip install -r requirements.txt
pytest tests/ -v
```

## Стек
- Python 3.12, Twisted, Klein
- PostgreSQL 16, txpostgres
- PyYAML, Jinja2 (SandboxedEnvironment)
- Docker, docker-compose
