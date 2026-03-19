# Wallets API

Асинхронный сервис кошельков на FastAPI + SQLAlchemy + PostgreSQL.

## Функционал

- Создание кошелька
- Получение баланса
- Операции `DEPOSIT` и `WITHDRAW`
- Атомарные изменения баланса

## Требования

- Python 3.13+
- Poetry 2+
- PostgreSQL 14+

## Локальный запуск

1. Создайте виртуальное окружение:
```bash    
python -m venv .venv
.\.venv\Scripts\activate
```

2. Установите зависимости:

```bash
poetry install
```

3. Подготовьте переменные окружения:

```bash
cp .env.example .env
cp .env.test.example .env.test
```

4. Примените миграции:

```bash
alembic upgrade head
```

5. Запустите API:

```bash
python -m src.main
```

## Тесты

Запуск:

```bash
python -m pytest -q
```

Перед тестами автоматически выполняется:

- Проверка `ENV_FILE=.env.test`
- Проверка, что `DB_NAME` содержит `test`
- Удаление прошлой тестовой БД
- Создание новой тестовой БД
- Прогон миграций `alembic upgrade head`

Это защищает от случайного удаления основной БД.

## Docker

Запуск:

```bash
docker compose up --build
```

API будет доступен на `http://localhost:8000`.

## Эндпоинты

- `POST /api/v1/wallets/create`
- `GET /api/v1/wallets/{wallet_uuid}`
- `POST /api/v1/wallets/{wallet_uuid}/operation`

Пример тела операции:

```json
{
  "operation_type": "DEPOSIT",
  "amount": 100
}
```
