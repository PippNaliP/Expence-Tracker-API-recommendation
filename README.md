# Expense Tracker API

Минимальный, но полностью рабочий бэкенд для приложения личного учёта финансов.

## 🚀 Технологии

- **Python 3.14**
- **FastAPI** - современный веб-фреймворк
- **SQLAlchemy** (async) - ORM для работы с БД
- **Alembic** - миграции БД
- **PostgreSQL** - база данных
- **uv** - менеджер зависимостей
- **Docker & Docker Compose** - контейнеризация

## 📁 Структура проекта

```
.
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── auth.py           # Аутентификация
│   │   │   ├── categories.py     # Категории
│   │   │   ├── transactions.py   # Транзакции
│   │   │   ├── statistics.py     # Статистика
│   │   │   └── router.py         # Главный роутер API v1
│   │   └── dependencies.py       # Зависимости (аутентификация)
│   ├── core/
│   │   ├── config.py             # Конфигурация приложения
│   │   ├── database.py           # Настройка БД
│   │   └── security.py           # JWT и хеширование паролей
│   ├── models/
│   │   ├── user.py               # Модель пользователя
│   │   ├── category.py           # Модель категории
│   │   └── transaction.py        # Модель транзакции
│   ├── schemas/
│   │   ├── user.py               # Pydantic схемы пользователя
│   │   ├── category.py           # Pydantic схемы категории
│   │   ├── transaction.py        # Pydantic схемы транзакции
│   │   └── statistics.py         # Pydantic схемы статистики
│   ├── services/
│   │   ├── auth.py               # Бизнес-логика аутентификации
│   │   ├── finance.py            # Бизнес-логика финансов
│   │   └── statistics.py         # Бизнес-логика статистики
│   └── main.py                   # Точка входа приложения
├── alembic/
│   ├── versions/                 # Миграции БД
│   └── env.py                    # Настройка Alembic
├── scripts/
│   └── start.sh                  # Скрипт запуска (миграции + сервер)
├── .env                          # Переменные окружения
├── Dockerfile                    # Docker образ
├── docker-compose.yml            # Docker Compose конфигурация
├── pyproject.toml                # Зависимости проекта
└── alembic.ini                   # Конфигурация Alembic
```

## 🔧 Установка и запуск

### Предварительные требования

- Docker и Docker Compose
- uv (для локальной разработки)

### Запуск через Docker

1. Склонируйте репозиторий

2. Убедитесь, что `.env` файл существует и содержит правильные настройки

3. Запустите приложение:

```bash
docker-compose up --build
```

API будет доступен по адресу: `http://localhost:8001` (PostgreSQL на порту 5433)

### Локальная разработка (без Docker)

1. Установите зависимости:

```bash
uv sync
```

2. Запустите PostgreSQL (например, через Docker):

```bash
docker run -d \
  --name expense_tracker_db \
  -e POSTGRES_USER=expense_user \
  -e POSTGRES_PASSWORD=expense_password \
  -e POSTGRES_DB=expense_tracker \
  -p 5432:5432 \
  postgres:16-alpine
```

3. Обновите `.env` файл для локального подключения:

```env
DATABASE_URL=postgresql+asyncpg://expense_user:expense_password@localhost:5432/expense_tracker
```

4. Примените миграции:

```bash
uv run alembic upgrade head
```

5. Запустите сервер:

```bash
uv run uvicorn app.main:app --reload
```

## 📚 API Документация

После запуска приложения документация доступна по адресам:

- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## 🔐 Аутентификация

API использует JWT токены для аутентификации.

### Регистрация

```bash
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "yourpassword"
}
```

При регистрации автоматически создаются категории по умолчанию:
- **Доходы**: Зарплата, Подработка, Инвестиции
- **Расходы**: Продукты, Транспорт, Развлечения, Коммунальные услуги

### Вход

```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "yourpassword"
}
```

Ответ:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### Использование токена

Для всех защищённых эндпоинтов добавьте заголовок:

```
Authorization: Bearer YOUR_ACCESS_TOKEN
```

## 📊 Основные эндпоинты

### Категории

- `GET /api/v1/categories` - Получить все категории
- `POST /api/v1/categories` - Создать категорию
- `GET /api/v1/categories/{id}` - Получить категорию
- `PUT /api/v1/categories/{id}` - Обновить категорию
- `DELETE /api/v1/categories/{id}` - Удалить категорию

### Транзакции

- `GET /api/v1/transactions` - Получить все транзакции
- `POST /api/v1/transactions` - Создать транзакцию
- `GET /api/v1/transactions/{id}` - Получить транзакцию
- `PUT /api/v1/transactions/{id}` - Обновить транзакцию
- `DELETE /api/v1/transactions/{id}` - Удалить транзакцию

### Статистика

- `GET /api/v1/statistics/summary` - Получить сводку по финансам

Ответ:
```json
{
  "total_income": 50000.00,
  "total_expense": 30000.00,
  "balance": 20000.00,
  "transactions_count": 15
}
```

## 🛡️ Безопасность

- ✅ JWT аутентификация
- ✅ Хеширование паролей через bcrypt
- ✅ Изоляция данных по user_id (никаких межпользовательских утечек)
- ✅ Валидация данных через Pydantic
- ✅ SQL injection защита через SQLAlchemy ORM
- ✅ CORS настройки (настройте для production!)

## 🗄️ База данных

### Модели

**User**
- id (int, PK)
- email (string, unique)
- hashed_password (string)
- created_at (datetime)

**Category**
- id (int, PK)
- name (string)
- type (enum: income/expense)
- user_id (int, FK)
- is_default (bool)

**Transaction**
- id (int, PK)
- amount (decimal)
- description (string, nullable)
- date (date)
- category_id (int, FK)
- user_id (int, FK)
- created_at (datetime)

### Миграции

Создать новую миграцию:

```bash
uv run alembic revision --autogenerate -m "description"
```

Применить миграции:

```bash
uv run alembic upgrade head
```

Откатить миграцию:

```bash
uv run alembic downgrade -1
```

## 🧪 Тестирование

```bash
# Установить dev зависимости
uv sync --group dev

# Запустить тесты (когда они будут созданы)
uv run pytest
```

## 📝 Переменные окружения

| Переменная | Описание | По умолчанию |
|-----------|----------|--------------|
| `DATABASE_URL` | URL подключения к PostgreSQL | - |
| `SECRET_KEY` | Секретный ключ для JWT | - |
| `ALGORITHM` | Алгоритм JWT | HS256 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Время жизни токена | 30 |
| `APP_NAME` | Название приложения | Expense Tracker API |
| `DEBUG` | Режим отладки | False |

## 🐛 Отладка

Посмотреть логи Docker:

```bash
docker-compose logs -f app
```

Подключиться к контейнеру:

```bash
docker exec -it expense_tracker_app /bin/bash
```

Подключиться к PostgreSQL:

```bash
docker exec -it expense_tracker_db psql -U expense_user -d expense_tracker
```

## 📄 Лицензия

MIT

