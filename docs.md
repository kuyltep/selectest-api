# Документация проекта Selectel Vacancies API

## 📋 Содержание
1. [Обзор проекта](#обзор-проекта)
2. [Архитектура приложения](#архитектура-приложения)
3. [Структура проекта](#структура-проекта)
4. [Описание модулей](#описание-модулей)
5. [Выявленные проблемы](#выявленные-проблемы)
6. [Рекомендации по улучшению](#рекомендации-по-улучшению)

---

## Обзор проекта

### Назначение
**Selectel Vacancies API** — это FastAPI приложение для парсинга публичных вакансий с API Selectel, их хранения в PostgreSQL и предоставления REST API с функциональностью CRUD операций.

### Основной функционал
- **Парсинг вакансий** из внешнего API (`https://api.selectel.ru/proxy/public/employee/api/public/vacancies`)
- **Сохранение вакансий** в PostgreSQL базу данных
- **Автоматическое получение** новых вакансий по расписанию (APScheduler)
- **CRUD операции** через REST API для управления вакансиями
- **Фильтрация вакансий** по режиму работы (timetable_mode) и городу

### Стек технологий
- **Framework**: FastAPI
- **ASGI Server**: Uvicorn
- **ORM**: SQLAlchemy 2.0 (async)
- **Database**: PostgreSQL с asyncpg
- **Migrations**: Alembic
- **Scheduling**: APScheduler
- **HTTP Client**: httpx (async)
- **Validation**: Pydantic / Pydantic Settings
- **Containerization**: Docker / Docker Compose

---

## Архитектура приложения

### Общая модель
```
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI Application                     │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         API Layer (app/api/v1/)                      │   │
│  │  - Router: GET/POST/PUT/DELETE /api/v1/vacancies/   │   │
│  │  - Parser: POST /api/v1/parse/                       │   │
│  └──────────────────────────────────────────────────────┘   │
│                          ↓                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │      Service Layer (app/services/)                   │   │
│  │  - parser.py: Парсинг вакансий из внешнего API      │   │
│  │  - scheduler.py: Планирование парсинга              │   │
│  └──────────────────────────────────────────────────────┘   │
│                          ↓                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │      CRUD Layer (app/crud/)                          │   │
│  │  - vacancy.py: Операции над вакансиями в БД         │   │
│  └──────────────────────────────────────────────────────┘   │
│                          ↓                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │    Data Access Layer (app/models/, app/db/)          │   │
│  │  - session.py: AsyncSession, engine                  │   │
│  │  - vacancy.py: ORM модель для вакансий              │   │
│  └──────────────────────────────────────────────────────┘   │
│                          ↓                                    │
│              ┌──────────────────────┐                        │
│              │   PostgreSQL DB      │                        │
│              └──────────────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

### Поток данных

1. **При запуске приложения** (`on_startup`):
   - Срабатывает первичный парсинг вакансий
   - Запускается планировщик APScheduler

2. **Автоматическое парсинг** (по расписанию):
   - Каждые N минут (по умолчанию 5) запускается `parse_and_store()`
   - Парсинг выполняется асинхронно без блокировки API

3. **API запросы**:
   - GET `/api/v1/vacancies/` — список вакансий с фильтрацией
   - GET `/api/v1/vacancies/{id}` — детали вакансии
   - POST `/api/v1/vacancies/` — создание вакансии
   - PUT `/api/v1/vacancies/{id}` — обновление вакансии
   - DELETE `/api/v1/vacancies/{id}` — удаление вакансии
   - POST `/api/v1/parse/` — ручной запуск парсинга

---

## Структура проекта

```
selectest-api/
├── app/                                  # Основной пакет приложения
│   ├── __init__.py
│   ├── main.py                           # Точка входа FastAPI (EVENT HANDLERS, ROUTER)
│   │
│   ├── api/                              # REST API эндпоинты
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── router.py                 # Главный роутер (включает vacancies и parse)
│   │   │   ├── vacancies.py              # Endpoints для CRUD операций вакансий
│   │   │   └── parse.py                  # Endpoint для ручного парсинга
│   │
│   ├── core/                             # Конфигурация и логирование
│   │   ├── __init__.py
│   │   ├── config.py                     # Pydantic Settings для env переменных
│   │   └── logging.py                    # Setup логирования
│   │
│   ├── services/                         # Бизнес-логика
│   │   ├── __init__.py
│   │   ├── parser.py                     # Логика парсинга вакансий из внешнего API
│   │   └── scheduler.py                  # Инициализация APScheduler
│   │
│   ├── crud/                             # Data Access Layer (операции с БД)
│   │   ├── __init__.py
│   │   └── vacancy.py                    # CRUD функции для модели Vacancy
│   │
│   ├── models/                           # SQLAlchemy ORM модели
│   │   ├── __init__.py
│   │   └── vacancy.py                    # Модель таблицы vacancies
│   │
│   ├── db/                               # Конфигурация БД
│   │   ├── __init__.py
│   │   ├── base.py                       # DeclarativeBase для ORM
│   │   └── session.py                    # Engine и AsyncSessionMaker
│   │
│   └── schemas/                          # Pydantic модели (валидация/сериализация)
│       ├── __init__.py
│       ├── vacancy.py                    # Pydantic схемы для Vacancy (Base, Create, Update, Read)
│       └── external.py                   # Pydantic схемы для парсинга внешнего API
│
├── alembic/                              # Миграции БД (Alembic)
│   ├── env.py                            # Конфигурация Alembic (async migrations)
│   ├── script.py.mako                    # Шаблон для новых миграций
│   └── versions/
│       └── 0001_create_vacancies.py      # Миграция создания таблицы vacancies
│
├── main.py                               # Точка входа проекта (неиспользуется)
├── requirements.txt                      # Python зависимости
├── pyproject.toml                        # Metadata проекта
├── Dockerfile                            # Контейнеризация приложения
├── docker-compose.yml                    # Оркестрация контейнеров (app + PostgreSQL)
├── alembic.ini                           # Конфигурация Alembic
├── README.md                             # Документация по быстрому старту
└── example.json                          # Пример формата данных
```

---

## Описание модулей

### Core Модули

#### 1. **app/main.py** — Инициализация FastAPI приложения

**Ответственность:**
- Создание FastAPI приложения и настройка титула
- Подключение API роутера
- Управление жизненным циклом приложения (startup/shutdown события)
- Инициализация логирования
- Управление планировщиком (APScheduler)

**Ключевые компоненты:**
```python
- app = FastAPI(title="Selectel Vacancies API")  # FastAPI инстанс
- app.include_router(api_router)                   # Подключение routes
- setup_logging()                                  # Инициализация логирования
- @app.on_event("startup")                        # Парсинг при старте + запуск scheduler
- @app.on_event("shutdown")                       # Graceful shutdown scheduler
- async _run_parse_job()                          # Обертка для парсинга с обработкой ошибок
- _scheduler: AsyncIOScheduler                    # Глобальная переменная планировщика
```

**Проблемы:**
- ⚠️ Использование `@app.on_event()` (deprecated в FastAPI 0.93+)
- ⚠️ Глобальная переменная `_scheduler` — плохая практика
- ⚠️ Парсинг блокирует startup (может долго выполняться)

---

#### 2. **app/core/config.py** — Конфигурация приложения

**Ответственность:**
- Управление переменными окружения через Pydantic Settings
- Чтение `.env` файла
- Значения по умолчанию для конфигурации

**Параметры:**
```python
- database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/postgres_typo"
- log_level: str = "INFO"              # Уровень логирования
- parse_schedule_minutes: int = 5      # Интервал парсинга в минутах
```

**Проблемы:**
- ⚠️ Опечатка в названии БД: "postgres_typo" вместо "postgres"
- ⚠️ Конфигурация хардкодирована (должна быть в .env)
- ❌ Нет валидации URI (неправильная строка подключения не заметится)

---

#### 3. **app/core/logging.py** — Логирование

**Ответственность:**
- Setup базового логирования для всего приложения
- Форматирование лог-сообщений

**Проблемы:**
- ⚠️ Использование `logging.basicConfig()` — не гибко для production
- ⚠️ Нет структурированного логирования (json logs для обработки)
- ⚠️ Нет логирования в файлы
- ❌ Не используется structured logging для production окружений

---

### API Layer

#### 4. **app/api/v1/router.py** — Главный роутер

**Ответственность:**
- Централизованное включение всех API роутеров
- Префиксирование всех endpoints с `/api/v1`

**Код:**
```python
api_router = APIRouter(prefix="/api/v1")
api_router.include_router(vacancies_router)      # /api/v1/vacancies/*
api_router.include_router(parse_router)          # /api/v1/parse*
```

**Хорошо:**
- ✅ Следует best practice для версионирования API
- ✅ Централизованное управление префиксом

---

#### 5. **app/api/v1/vacancies.py** — CRUD операции вакансий

**Ответственность:**
- Все endpoints для работы с вакансиями
- Валидация запросов и обработка ошибок

**Endpoints:**
| Метод | Path | Описание |
|-------|------|---------|
| GET | `/vacancies/` | Список вакансий с фильтрацией |
| GET | `/vacancies/{id}` | Получить вакансию по ID |
| POST | `/vacancies/` | Создать новую вакансию |
| PUT | `/vacancies/{id}` | Обновить вакансию |
| DELETE | `/vacancies/{id}` | Удалить вакансию |

**Параметры фильтрации:**
- `timetable_mode_name` — фильтр по режиму работы (like запрос)
- `city` — фильтр по городу (like запрос)

**Проблемы:**
- ⚠️ Использование `Depends(get_session)` дублируется в обоих файлах (vacancies.py и parse.py)
- ⚠️ `list()` параметр переименован с `city_name` на `city` (несогласованность)
- ⚠️ POST возвращает JSONResponse вместо стандартного response при дублировании (inconsistent)
- ❌ Нет пагинации — может вернуться очень большой список
- ❌ Нет сортировки/ordering контроля
- ❌ Нет rate limiting

**Хорошее:**
- ✅ Правильная обработка 404 ошибок
- ✅ Правильные HTTP статус коды (201 для CREATE)
- ✅ Использование response_model для документации

---

#### 6. **app/api/v1/parse.py** — Ручной парсинг

**Ответственность:**
- Предоставить endpoint для ручного запуска парсинга
- Вернуть количество созданных вакансий

**Endpoint:**
```
POST /api/v1/parse/ → {"created": int}
```

**Хорошо:**
- ✅ Простой и понятный

**Проблемы:**
- ⚠️ Дублирование `get_session()` функции (должна быть в общем файле)
- ❌ Нет защиты от одновременного выполнения (race condition)

---

### Services Layer

#### 7. **app/services/parser.py** — Парсинг вакансий

**Ответственность:**
- Получение вакансий из внешнего API (Selectel)
- Трансформация данных из внешнего формата во внутренний
- Сохранение/обновление через CRUD операции

**Основной процесс:**
1. Fetch первой страницы вакансий
2. Трансформировать данные в нужный формат
3. Upsert в БД
4. Если есть еще страницы → перейти к следующей
5. Логировать количество созданных вакансий

**Параметры HTTP запроса:**
```python
API_URL = "https://api.selectel.ru/proxy/public/employee/api/public/vacancies"
params = {"per_page": 1000, "page": page}
timeout = httpx.Timeout(10.0, read=20.0)
```

**Проблемы:**
- ⚠️ Директно передается `AsyncSession` (тесная связь с БД)
- ⚠️ Нет retry логики при сетевых ошибках
- ⚠️ `external_id` может быть null в модели, но используется как уникальный ключ
- ❌ Нет обработки случая, когда внешний API недоступен (возвращает 0)
- ❌ Timeout хардкодирован (должен быть в конфиге)
- ❌ Нет кеширования (может парсить одни и те же данные)

---

#### 8. **app/services/scheduler.py** — Планировщик

**Ответственность:**
- Создание и конфигурация APScheduler для фонового парсинга

**Конфигурация задачи:**
```python
trigger="interval"              # Интервальный триггер
seconds=settings.parse_schedule_minutes  # Интервал из конфига
coalesce=True                   # Объединить пропущенные запуски
max_instances=1                 # Максимум 1 экземпляр одновременно
```

**Хорошо:**
- ✅ `max_instances=1` предотвращает race conditions
- ✅ `coalesce=True` предотвращает накопление задач

**Проблемы:**
- ⚠️ Нет error callbacks при ошибке задачи
- ❌ Scheduler запускается в том же процессе (на scale это проблема)
- ❌ Нет мониторинга успеха/ошибок

---

### CRUD Layer

#### 9. **app/crud/vacancy.py** — Операции с вакансиями

**Ответственность:**
- Все операции с таблицей `vacancies` в БД

**Функции:**

| Функция | Описание |
|---------|---------|
| `get_vacancy(id)` | Получить вакансию по ID |
| `get_vacancy_by_external_id(ext_id)` | Получить вакансию по внешнему ID |
| `list_vacancies(filter_mode, filter_city)` | Список с фильтрацией |
| `create_vacancy(data)` | Создать новую (atomic) |
| `update_vacancy(vacancy, data)` | Обновить существующую |
| `delete_vacancy(vacancy)` | Удалить вакансию |
| `upsert_external_vacancies(payloads)` | Batch upsert для парсера |

**Особенности `upsert_external_vacancies`:**
- Получает список payload'ов от парсера
- Для каждого проверяет наличие по external_id
- Если есть → обновляет, если нет → создает
- Возвращает количество созданных

**Проблемы:**
- ⚠️ Нет Transaction Management для batch операций
- ⚠️ Поиск `external_id` в памяти неэффективен для больших объемов
- ❌ `delete_vacancy` использует `session.delete()` со скалярной моделью (может быть проблема)
- ❌ Нет тестов

**Хорошо:**
- ✅ Используется параметризованные запросы (защита от SQL инъекций)
- ✅ Async/await для не-блокирующих операций
- ✅ Правильное использование SQLAlchemy 2.0 API

---

### Models Layer

#### 10. **app/models/vacancy.py** — ORM модель

**Ответственность:**
- Определение структуры таблицы `vacancies` в PostgreSQL

**Поля:**
| Поле | Тип | Описание |
|------|-----|---------|
| `id` | Integer | Первичный ключ (autoincrement) |
| `title` | String | Название вакансии |
| `timetable_mode_name` | String | Режим работы (Full-time, Part-time и т.д.) |
| `tag_name` | String | Тег/категория вакансии |
| `city_name` | String (nullable) | Город |
| `published_at` | DateTime(tz) | Дата публикации в исходном API |
| `is_remote_available` | Boolean | Доступна ли удаленная работа |
| `is_hot` | Boolean | Горячая вакансия (featured) |
| `created_at` | DateTime(tz) | Дата добавления в нашу БД |
| `external_id` | Integer (nullable) | ID из API Selectel (UNIQUE) |

**Ограничения:**
- Unique constraint на `external_id` (предотвращает дубликаты)

**Проблемы:**
- ⚠️ Строковые поля не имеют max length (может быть проблемой для индексов)
- ❌ Нет индексов на часто запрашиваемые поля (тектable_mode_name, city_name)
- ❌ Большой потенциал для денормализации в future
- ❌ Нет soft-delete логики (удаление физическое)

**Хорошо:**
- ✅ Использование `Mapped` и `mapped_column` (современный SQLAlchemy 2.0 синтаксис)
- ✅ Timezone-aware datetime
- ✅ Default значения для boolean полей

---

### Schemas Layer

#### 11. **app/schemas/vacancy.py** — Pydantic схемы

**Ответственность:**
- Валидация входящих данных
- Сериализация исходящих данных
- Type hints для API documentation

**Схемы:**

**VacancyBase:**
```python
# Базовые поля - используются во всех других схемах
- title, timetable_mode_name, tag_name, city_name
- published_at, is_remote_available, is_hot, external_id
```

**VacancyCreate (наследует от VacancyBase):**
- Используется при POST запросе
- Не включает `id` и `created_at`

**VacancyUpdate (наследует от VacancyBase):**
- Используется при PUT запросе
- Полная замена объекта (не partial update)

**VacancyRead (наследует от VacancyBase):**
- Используется для ответа (response_model)
- Включает `id` и `created_at`
- `ConfigDict(from_attributes=True)` — совместимость с ORM объектами

**Проблемы:**
- ⚠️ Нет валидации полей (min_length, pattern и т.д.)
- ❌ `datetime` поля не имеют timezone info в схеме
- ❌ `external_id` может быть null, но это уникальное поле
- ❌ `VacancyUpdate` не позволяет partial update (все поля требуются)

**Хорошо:**
- ✅ Использование наследования для переиспользования кода
- ✅ `from_attributes=True` для ORM интеграции

---

#### 12. **app/schemas/external.py** — Схемы внешнего API

**Ответственность:**
- Валидация данных от внешнего API Selectel
- Парсинг JSON ответа

**Структура:**
```python
ExternalVacanciesResponse (главная)
├── items: List[ExternalVacancyItem]
│   ├── id
│   ├── title
│   ├── timetable_mode: ExternalTimetableMode
│   │   ├── id
│   │   └── name
│   ├── tag: ExternalTag
│   │   ├── id
│   │   ├── name
│   │   └── description
│   ├── city: Optional[ExternalCity]
│   │   ├── id
│   │   └── name
│   ├── published_at
│   ├── is_remote_available
│   └── is_hot
├── item_count
├── items_per_page
├── page
└── page_count
```

**Проблемы:**
- ⚠️ `ExternalCity` может быть None, но `city.name` используется в парсере без проверки
- ❌ Нет использования Field(alias=) для многих полей (хрупко)
- ⚠️ Нет валидации структуры (minItems, constraints и т.д.)

---

### Database Layer

#### 13. **app/db/session.py** — Конфигурация БД

**Ответственность:**
- Создание SQLAlchemy engine для асинхронного доступа
- Создание SessionMaker для создания сессий

**Ключевые компоненты:**
```python
engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True  # Ping перед использованием коннекта
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False  # Не очищать объекты после commit
)
```

**Проблемы:**
- ⚠️ Нет конфигурации pool size для production
- ⚠️ Нет echo для логирования SQL в development
- ❌ Нет retry logic для подключения к БД

---

#### 14. **app/db/base.py** — Base класс для моделей

**Ответственность:**
- Предоставить DeclarativeBase для всех ORM моделей

```python
class Base(DeclarativeBase):
    pass
```

**Хорошо:**
- ✅ Простая и правильная реализация
- ✅ Совместима с Alembic

---

### Database Migrations

#### 15. **alembic/** — Управление миграциями

**Файлы:**

**env.py:**
- Конфигурация alembic для async migrations
- Поддерживает двойной режим (online/offline)
- Использует `settings.database_url` из конфига

**versions/0001_create_vacancies.py:**
- Начальная миграция, создает таблицу `vacancies`
- Включает все колонки и constraints

**alembic.ini:**
- Конфиг файл (относительно стандартный)

**Хорошо:**
- ✅ Async миграции (важно для async приложения)
- ✅ Автоматическое выполнение при docker-compose up

---

## Выявленные проблемы

### 🔴 КРИТИЧЕСКИЕ

1. **Опечатка в названии БД** (`postgres_typo`)
   - **Файл:** [app/core/config.py](app/core/config.py#L8)
   - **Проблема:** Название БД содержит опечатку "typo"
   - **Влияние:** При изменении переменной окружения может привести к ошибкам подключения
   - **Решение:** Исправить на "postgres"

2. **Race condition при парсинге**
   - **Файл:** [app/api/v1/parse.py](app/api/v1/parse.py)
   - **Проблема:** Если API endpoint вызовут одновременно, может запуститься два парсинга
   - **Влияние:** Дублирование данных в БД
   - **Решение:** Добавить lock или использовать distributed lock

3. **Потенциальная ошибка при null city_name**
   - **Файл:** [app/services/parser.py](app/services/parser.py#L35)
   - **Проблема:** `item.city.name.strip()` может упасть если city == None
   - **Влияние:** Ошибка парсинга при наличии вакансий без города
   - **Решение:** Добавить проверку `if item.city`

---

### 🟠 СЕРЬЕЗНЫЕ

1. **Использование deprecated `@app.on_event()`**
   - **Файл:** [app/main.py](app/main.py#L22-L30)
   - **Проблема:** `@app.on_event()` deprecated в FastAPI 0.93+
   - **Решение:** Использовать `lifespan` context manager (FastAPI 0.93+) или `@asynccontextmanager`

2. **Глобальная переменная для scheduler**
   - **Файл:** [app/main.py](app/main.py#L16)
   - **Проблема:** `_scheduler = None` — глобальное состояние, плохая практика
   - **Решение:** Использовать DI или context

3. **Отсутствие пагинации в LIST endpoint**
   - **Файл:** [app/api/v1/vacancies.py](app/api/v1/vacancies.py#L22-L31)
   - **Проблема:** GET `/vacancies/` вернет ВСЕ записи, может быть огромный ответ
   - **Решение:** Добавить skip/limit параметры и использовать `limit()` в query

4. **Дублирование `get_session()` функции**
   - **Файл:** [app/api/v1/vacancies.py](app/api/v1/vacancies.py#L17-L20) и [app/api/v1/parse.py](app/api/v1/parse.py#L9-L12)
   - **Проблема:** Одна и та же функция определена в двух местах
   - **Решение:** Создать общий файл ([app/api/v1/dependencies.py](app/api/v1/dependencies.py)) или использовать в инициализации приложения

5. **Несогласованность параметров фильтра**
   - **Файл:** [app/api/v1/vacancies.py](app/api/v1/vacancies.py#L22)
   - **Проблема:** Параметр называется `city`, а функция ищет `city_name`
   - **Решение:** Переименовать для согласованности или использовать `Query(alias="city_name")`

---

### 🟡 УМЕРЕННЫЕ

1. **Отсутствие структурированного логирования**
   - **Файл:** [app/core/logging.py](app/core/logging.py)
   - **Проблема:** Используется базовое `logging.basicConfig()`, нет структурированного логирования для production
   - **Решение:** Использовать `structlog` или `python-json-logger`

2. **Нет retry логики в парсере**
   - **Файл:** [app/services/parser.py](app/services/parser.py)
   - **Проблема:** При сетевой ошибке парсинг просто отмечается как завершившийся
   - **Решение:** Добавить `tenacity` для retry логики с exponential backoff

3. **Hардкодированные timeout значения**
   - **Файл:** [app/services/parser.py](app/services/parser.py#L21)
   - **Проблема:** Timeout значения жестко закодированы в коде
   - **Решение:** Переместить в конфиг ([app/core/config.py](app/core/config.py))

4. **VacancyUpdate требует все поля (не partial)**
   - **Файл:** [app/schemas/vacancy.py](app/schemas/vacancy.py)
   - **Проблема:** PUT требует все поля, нет поддержки partial update
   - **Решение:** Создать `VacancyPartialUpdate` с `Optional` полями

5. **Отсутствие валидации в Pydantic схемах**
   - **Файл:** [app/schemas/vacancy.py](app/schemas/vacancy.py)
   - **Проблема:** Нет constraints для строк (min_length, max_length, pattern)
   - **Решение:** Добавить Field validators

6. **Нет индексов на часто запрашиваемые поля**
   - **Файл:** [app/models/vacancy.py](app/models/vacancy.py)
   - **Проблема:** Фильтрация по `timetable_mode_name` и `city_name` без индексов будет медленной
   - **Решение:** Добавить индексы: `Index("idx_timetable_city", "timetable_mode_name", "city_name")`

---

### 🔵 MINOR / BEST PRACTICES

1. **Парсинг блокирует startup приложения**
   - **Файл:** [app/main.py](app/main.py#L27)
   - **Проблема:** Первичный парсинг может долго работать, задерживая запуск приложения
   - **Рекомендация:** Запустить в фоновой задаче

2. **Нет .env.example файла для документирования переменных**
   - **Проблема:** Разработчики не знают, какие переменные нужны
   - **Решение:** Создать [.env.example](.env.example)

3. **Нет обработки случаев, когда external_id == None**
   - **Файл:** [app/schemas/vacancy.py](app/schemas/vacancy.py#L12) и [app/crud/vacancy.py](app/crud/vacancy.py#L58)
   - **Проблема:** `external_id` может быть None, но это уникальное поле
   - **Рекомендация:** Либо не позволять None, либо обработать правильно

4. **Нет обработки 204 No Content правильно**
   - **Файл:** [app/api/v1/vacancies.py](app/api/v1/vacancies.py#L75)
   - **Проблема:** DELETE возвращает 204, но функция -> None, что может быть confusing
   - **Решение:** Явно обозначить return type

---

## Рекомендации по улучшению

### SHORT TERM (Crítico)

- [ ] Исправить опечатку в названии БД (`postgres_typo` → `postgres`)
- [ ] Добавить защиту от race condition в парсере (distributed lock)
- [ ] Исправить потенциальный null pointer при `city.name.strip()`
- [ ] Дедублирования `get_session()` функции

### MEDIUM TERM (Важно)

#### 1. Обновить Lifecycle Management
```python
# Вместо @app.on_event()
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await _run_parse_job()
    _scheduler = create_scheduler(_run_parse_job)
    _scheduler.start()
    yield
    # Shutdown
    if _scheduler:
        _scheduler.shutdown(wait=False)

app = FastAPI(lifespan=lifespan)
```

#### 2. Добавить пагинацию
```python
@router.get("/", response_model=Page[VacancyRead])
async def list_vacancies_endpoint(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    ...
):
    # Использовать fastapi-pagination
```

#### 3. Добавить обработку ошибок при парсинге
```python
# Использовать tenacity для retry
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10)
)
async def fetch_page(client, page):
    ...
```

#### 4. Структурированное логирование
```python
# Использовать structlog
import structlog

logger = structlog.get_logger()

logger.info(
    "parsing_started",
    page=page,
    external_id=item.id,
    retry_count=retry_count
)
```

#### 5. Добавить Database индексы
```python
# В миграции
op.create_index(
    "idx_vacancy_timetable_city",
    "vacancies",
    ["timetable_mode_name", "city_name"]
)
op.create_index(
    "idx_vacancy_external_id",
    "vacancies",
    ["external_id"]
)
```

### LONG TERM (Future)

1. **Event-driven архитектура** — использовать event queue (RabbitMQ/Redis) вместо scheduler
2. **Caching** — добавить Redis для кеширования популярных запросов
3. **Full-text search** — использовать PostgreSQL full-text search или Elasticsearch
4. **Monitoring** — Prometheus metrics для мониторинга здоровья парсера
5. **Horizontal scaling** — использовать Celery вместо APScheduler для distributed jobs
6. **Data warehouse** — для аналитики вакансий
7. **Soft delete** — добавить поле `deleted_at` для сохранения истории

---

## Общие заключения

### Сильные стороны проекта:
✅ Современный стек (FastAPI, SQLAlchemy 2.0, async)
✅ Правильное использование Pydantic для валидации
✅ Использование Alembic для миграций
✅ Dockerизация с docker-compose
✅ Хороший API design с версионированием
✅ CRUD структура следует best practices

### Области для улучшения:
❌ Production-ready issues (распределенные блокировки, retry логика)
❌ Пагинация для списков
❌ Структурированное логирование
❌ Обработка edge cases (null values, race conditions)
❌ Performance optimization (индексы, кеширование)

### Архитектурный рейтинг:
- **REST API design:** 8/10 ✨
- **Error handling:** 5/10 ⚠️
- **Code organization:** 8/10 ✨
- **Database design:** 6/10 ⚠️
- **Production readiness:** 4/10 ❌
- **Testing:** 0/10 ❌ (нет тестов)

**Рекомендация:** Проект имеет хорошую архитектурную основу, но требует доработок для production использования. Priority: исправить critical issues, добавить пагинацию и retry логику.

---

## Файлы для приоритетного изучения

1. **app/main.py** — точка входа и lifecycle
2. **app/services/parser.py** — основная бизнес-логика парсинга
3. **app/api/v1/vacancies.py** — API endpoints
4. **app/crud/vacancy.py** — работа с БД
5. **app/models/vacancy.py** — структура данных БД

---

**Создано:** 2026-02-12  
**Версия:** 1.0  
**Статус:** Требует действия по критическим issues
