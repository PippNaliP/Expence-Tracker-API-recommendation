# 🚀 Быстрый старт Expense Tracker API

## ✅ Проект успешно запущен!

### 📊 Статус системы
- ✅ PostgreSQL: запущен на порту 5433
- ✅ FastAPI приложение: запущено на порту 8001
- ✅ Миграции: применены автоматически
- ✅ Категории по умолчанию: создаются при регистрации

### 🔗 Полезные ссылки
- **API**: http://localhost:8001
- **Swagger документация**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc
- **Health check**: http://localhost:8001/health

### 🎯 Быстрый тест

#### 1. Регистрация пользователя
```bash
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "yourpassword"
  }'
```

При регистрации автоматически создаются **7 категорий по умолчанию**:
- **Доходы**: Зарплата, Подработка, Инвестиции
- **Расходы**: Продукты, Транспорт, Развлечения, Коммунальные услуги

#### 2. Получение токена
```bash
curl -X POST http://localhost:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "yourpassword"
  }'
```

Ответ:
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

#### 3. Просмотр категорий
```bash
curl -X GET http://localhost:8001/api/v1/categories \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 4. Создание транзакции
```bash
curl -X POST http://localhost:8001/api/v1/transactions \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 50000,
    "description": "Зарплата за декабрь",
    "date": "2025-12-01",
    "category_id": 1
  }'
```

#### 5. Просмотр статистики
```bash
curl -X GET http://localhost:8001/api/v1/statistics/summary \
  -H "Authorization: Bearer YOUR_TOKEN"
```

Ответ:
```json
{
  "total_income": "50000.00",
  "total_expense": "15000.00",
  "balance": "35000.00",
  "transactions_count": 2
}
```

### 🎛️ Управление контейнерами

```bash
# Остановить все контейнеры
docker-compose down

# Запустить контейнеры
docker-compose up -d

# Перезапустить приложение
docker-compose restart app

# Посмотреть логи
docker logs expense_tracker_app -f

# Посмотреть статус
docker-compose ps
```

### 🗄️ Работа с базой данных

```bash
# Подключиться к PostgreSQL
docker exec -it expense_tracker_db psql -U expense_user -d expense_tracker

# Посмотреть таблицы
\dt

# Выйти
\q
```

### 📦 Локальная разработка (без Docker)

1. Установите зависимости:
```bash
uv sync
```

2. Запустите PostgreSQL (если не запущен):
```bash
# PostgreSQL уже запущен в Docker на порту 5433
```

3. Обновите `.env` для локального подключения:
```env
DATABASE_URL=postgresql+asyncpg://expense_user:expense_password@localhost:5433/expense_tracker
```

4. Примените миграции:
```bash
uv run alembic upgrade head
```

5. Запустите сервер:
```bash
uv run uvicorn app.main:app --reload --port 8000
```

### 🔐 Безопасность

- JWT токены действительны 30 минут (настраивается в `.env`)
- Пароли хешируются с использованием bcrypt
- Все данные изолированы по user_id
- Нельзя удалить/изменить категории по умолчанию
- CORS настроен для всех источников (измените в production!)

### 📚 Структура эндпоинтов

#### Аутентификация (`/api/v1/auth`)
- `POST /register` - Регистрация
- `POST /login` - Вход
- `GET /me` - Текущий пользователь

#### Категории (`/api/v1/categories`)
- `GET /` - Все категории
- `POST /` - Создать категорию
- `GET /{id}` - Получить категорию
- `PUT /{id}` - Обновить категорию
- `DELETE /{id}` - Удалить категорию

#### Транзакции (`/api/v1/transactions`)
- `GET /` - Все транзакции
- `POST /` - Создать транзакцию
- `GET /{id}` - Получить транзакцию
- `PUT /{id}` - Обновить транзакцию
- `DELETE /{id}` - Удалить транзакцию

#### Статистика (`/api/v1/statistics`)
- `GET /summary` - Сводка по финансам

### 🐛 Отладка

Если что-то не работает:

1. **Проверьте логи приложения**:
```bash
docker logs expense_tracker_app --tail 50
```

2. **Проверьте логи базы данных**:
```bash
docker logs expense_tracker_db --tail 50
```

3. **Проверьте статус контейнеров**:
```bash
docker-compose ps
```

4. **Перезапустите всё**:
```bash
docker-compose down
docker-compose up -d --build
```

### 🎨 Особенности реализации

- ✅ Python 3.14
- ✅ FastAPI + uvicorn
- ✅ SQLAlchemy 2.0 (async режим)
- ✅ Alembic миграции (применяются автоматически)
- ✅ PostgreSQL 16
- ✅ JWT аутентификация
- ✅ bcrypt хеширование паролей
- ✅ uv менеджер зависимостей
- ✅ Docker + Docker Compose
- ✅ Изоляция данных по пользователям
- ✅ Автоматическое создание категорий

### 📝 TODO для production

- [ ] Изменить SECRET_KEY в `.env`
- [ ] Настроить CORS для конкретных доменов
- [ ] Добавить rate limiting
- [ ] Настроить логирование (Sentry, etc)
- [ ] Добавить backup базы данных
- [ ] Добавить мониторинг (Prometheus, Grafana)
- [ ] Добавить тесты (pytest)
- [ ] Настроить CI/CD

---

**Готово! Приложение полностью функционально и готово к использованию! 🎉**

