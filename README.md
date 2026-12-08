# Лабораторная работа № 7. Асинхронное программирование в FastAPI

**Выполнил:** Кулякин Арсентий, группа КБ-241  
**Репозиторий:** [github.com/SENN142/PYqt7](https://github.com/SENN142/PYqt7)  
**Стек технологий:** Python 3.14, FastAPI, Uvicorn, Pydantic Settings, `asyncio`, `httpx`, `websockets`, Redis (`redis.asyncio`), `uv`

---

## 1. Описание проекта

Асинхронный веб-сервис на базе **FastAPI**, демонстрирующий современные паттерны обработки фоновых, длительных и блокирующих задач в Python:

* **Мгновенные фоновые задачи (`BackgroundTasks`)** — отправка уведомлений без задержки ответа клиенту.
* **Последовательная очередь задач (`asyncio.Queue`)** — фоновый воркер, запускаемый через `lifespan` приложения, гарантирует строгую очерёдность выполнения ресурсоёмких задач.
* **Неблокирующие CPU-bound вычисления (`asyncio.to_thread`)** — вынос синхронного блокирующего кода в пул потоков без остановки основного цикла событий (`event loop`).
* **Real-time мониторинг (`WebSocket`)** — потоковая передача прогресса выполнения задачи каждую секунду до её завершения.
* **Webhook-уведомления (`httpx.AsyncClient`)** — асинхронная отправка результата на внешний `callback_url` с поддержкой 3 повторных попыток при сетевых сбоях.
* **Персистентное хранилище (`Redis` + `TTL`)** — хранение состояний задач в Redis с автоматической очисткой устаревших ключей через 1 час (`3600` секунд).
* **Структурированное логирование (`logging`)** — сквозная трассировка жизненного цикла задач, очереди, WebSocket-сессий и повторных попыток доставки.

---

## 2. Структура проекта

```text
PYqt7/
├── app/
│   ├── routers/
│   │   ├── __init__.py      # Экспорт и объединение роутеров
│   │   ├── tasks.py         # REST API: уведомления, очередь задач, webhook-тест и CPU-вычисления
│   │   └── websocket.py     # WebSocket-маршрут /ws/task/{task_id} для стриминга статуса
│   ├── config.py            # Конфигурация приложения и Redis через pydantic-settings
│   ├── logger.py            # Настройка формата и уровней логирования (async_lab)
│   ├── main.py              # Точка входа FastAPI, подключение роутеров и запуск воркера в lifespan
│   ├── storage.py           # Асинхронный слой работы с Redis (create, update, get с TTL)
│   └── tasks.py             # Фоновая логика, очередь asyncio.Queue, callback с ретраями, to_thread
├── screenshots/             # Скриншоты тестирования эндпоинтов и работы сервиса
├── pyproject.toml           # Описание проекта и зависимостей (uv)
├── uv.lock                  # Зафиксированные версии пакетов
└── README.md                # Документация и отчёт по лабораторной работе
```

---

## 3. Требования и установка

### Предварительные требования
* **Python 3.12+** (проект разработан и протестирован на **Python 3.14**)
* Менеджер пакетов **`uv`** (или стандартный `pip`)
* Сервер **Redis** (запущенный локально на порту `6379`)

### Шаг 1. Клонирование репозитория
```powershell
git clone [https://github.com/SENN142/PYqt7.git](https://github.com/SENN142/PYqt7.git)
cd PYqt7
```

### Шаг 2. Установка зависимостей

**Вариант А — через `uv` (рекомендуемый):**
```powershell
uv sync
```
*(Если команда `uv` не найдена в текущей сессии PowerShell, предварительно добавьте путь:  
`$env:Path = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\.cargo\bin;$env:Path"`)*

**Вариант Б — через стандартный `pip` и `venv`:**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install fastapi uvicorn[standard] pydantic-settings httpx websockets redis
```

### Шаг 3. Настройка переменных окружения (опционально)
Приложение работает со значениями по умолчанию, но при необходимости их можно переопределить в файле `.env` в корне проекта:

| Переменная | Значение по умолчанию | Описание |
| :--- | :--- | :--- |
| `APP_NAME` | `FastAPI Async Lab` | Название приложения в заголовке Swagger UI |
| `REDIS_URL` | `redis://localhost:6379/0` | Строка подключения к серверу Redis |
| `TASK_TTL` | `3600` | Время жизни записи о задаче в Redis (в секундах, 1 час) |

Пример содержимого `.env`:
```env
APP_NAME="FastAPI Async Lab"
REDIS_URL="redis://localhost:6379/0"
TASK_TTL=3600
```

---

## 4. Запуск проекта

Для полноценной работы сервиса необходимо запустить **Redis** и **Uvicorn-сервер**.

### 1. Запуск сервера Redis (порт `6379`)
* **Через Docker (рекомендуется):**
  ```powershell
  docker run -d --name lab7-redis -p 6379:6379 redis
  ```
* **Через WSL (Ubuntu на Windows):**
  ```powershell
  wsl -e sudo service redis-server start
  ```
* **Нативный Redis-совместимый сервер для Windows (Memurai):**
  ```powershell
  winget install Memurai.MemuraiDeveloper
  ```
  *(Служба Memurai запускается автоматически в фоне на порту `6379`.)*

### 2. Запуск FastAPI-приложения
```powershell
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

После запуска сервис доступен по адресам:
* **Базовый URL API:** `http://127.0.0.1:8000`
* **Интерактивная документация Swagger UI:** `http://127.0.0.1:8000/docs`
* **Альтернативная документация ReDoc:** `http://127.0.0.1:8000/redoc`

---

## 5. Справочник API и примеры проверки

| Метод / Протокол | Маршрут | Назначение |
| :--- | :--- | :--- |
| `GET` | `/` | Проверка доступности сервиса |
| `POST` | `/notify/email` | Мгновенный ответ с отправкой письма в фоне (`BackgroundTasks`) |
| `POST` | `/tasks/process` | Создание задачи в Redis, постановка в `asyncio.Queue` и опциональный `callback_url` |
| `GET` | `/tasks/{task_id}` | Получение текущего статуса (`pending`, `running`, `completed`, `error`) и прогресса |
| `POST` | `/tasks/webhook-test` | Локальный тестовый приёмник для проверки доставки callback-уведомлений |
| `POST` | `/tasks/compute` | Выполнение синхронной CPU-bound задачи в отдельном потоке (`asyncio.to_thread`) |
| `WS` | `/ws/task/{task_id}` | Потоковая передача обновлений прогресса задачи по WebSocket |

### Примеры тестирования

**1. Запуск длительной задачи с callback-уведомлением (`POST /tasks/process`):**
```json
{
  "name": "demo_task",
  "callback_url": "[http://127.0.0.1:8000/tasks/webhook-test](http://127.0.0.1:8000/tasks/webhook-test)"
}
```
*Ответ:*
```json
{
  "task_id": "e730c1df-3853-4f7a-9eaf-1a455b7d5916",
  "queue_size": 1
}
```

**2. Проверка реального времени через WebSocket (в консоли браузера `F12` на странице `/docs`):**
```javascript
fetch("/tasks/process", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({name: "ws_test"})
}).then(r => r.json()).then(({task_id}) => {
  console.log("Task ID:", task_id);
  const ws = new WebSocket(`ws://127.0.0.1:8000/ws/task/${task_id}`);
  ws.onmessage = (e) => console.log("WS:", JSON.parse(e.data));
});
```

**3. Проверка последовательной очереди из 3 задач (в консоли браузера):**
```javascript
Promise.all([1, 2, 3].map(i =>
  fetch("/tasks/process", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({name: `task_${i}`}) }).then(r => r.json()) )).then(tasks => { setTimeout(async () => { const statuses = await Promise.all(tasks.map(t => fetch(`/tasks/${t.task_id}`).then(r => r.json())));
    console.table(statuses);
  }, 1500);
});
```

---

## 6. Ход выполнения лабораторной работы

### Задание 1. Базовая структура FastAPI-приложения
Инициализирован проект с модульной архитектурой (`app/`, `routers/`, `config.py`), настроена валидация конфигурации через `pydantic-settings`.

![Swagger UI](screenshots/image1.png)

### Задание 2. Фоновая задача через `BackgroundTasks`
Эндпоинт `POST /notify/email` мгновенно возвращает статус клиенту, передавая 2-секундную операцию отправки письма в фоновый обработчик FastAPI.

![BackgroundTasks Swagger](screenshots/image2.png)

![BackgroundTasks Console](screenshots/image3.png)

### Задание 3. Длительная задача с опросом статуса (Polling)
Реализована генерация уникального идентификатора `task_id` (`uuid4`) и пошаговое обновление прогресса (10 шагов с интервалом 1 секунда). Клиент отслеживает состояние через `GET /tasks/{task_id}`.

![Start Long Task](screenshots/image4.png)

![Polling Progress](screenshots/image5.png)

![Polling Completed](screenshots/image6.png)

### Задание 4. Выполнение блокирующего кода через `asyncio.to_thread`
Синхронная CPU-bound функция `sync_cpu_bound` вынесена из основного цикла событий в отдельный поток с помощью `await asyncio.to_thread(...)`, благодаря чему сервер продолжает принимать параллельные запросы без задержек.

![Sync CPU Bound](screenshots/image7.png)

### Задание 5. Real-time обновления через WebSocket
Реализован WebSocket-маршрут `/ws/task/{task_id}`, отправляющий JSON-состояние задачи каждую секунду до достижения финального статуса `completed` или `error`.

![WebSocket Stream](screenshots/image8.png)

### Задание 6. Самостоятельная работа

#### 6.1. Очередь задач (`asyncio.Queue`) и последовательный воркер
Фоновый воркер запускается при старте приложения в `lifespan` и извлекает задачи из очереди строго по одной, исключая перегрузку сервера при одновременном поступлении запросов.

![Queue Worker](screenshots/image10.png)

#### 6.2. Callback-уведомления (`httpx.AsyncClient` с повторными попытками)
После завершения обработки задачи выполняется асинхронный `POST`-запрос на указанный `callback_url` с механизмом повторных попыток (3 попытки с задержкой 2 секунды).

![Callback Webhook](screenshots/image9.png)

#### 6.3. Логирование (`logging`)
Настроен единый логгер `async_lab`, фиксирующий время, уровень (`INFO`, `WARNING`, `ERROR`) и все ключевые события жизненного цикла задач.

![Logging](screenshots/image11.png)

#### 6.4. Хранилище в Redis с TTL
Словарь в оперативной памяти заменён на асинхронный клиент `redis.asyncio` с сохранением JSON-данных по ключу `task:{task_id}` и автоматическим удалением через 1 час (`ex=3600`).

![Redis Storage](screenshots/image12.png)

---

## 7. Выводы

* **`BackgroundTasks` и `asyncio.Queue` решают разные задачи:** `BackgroundTasks` оптимален для лёгких независимых операций (отправка писем, запись аудита), тогда как связка `asyncio.Queue` + фоновый воркер позволяет управлять очередностью и ограничивать одновременную нагрузку на ресурсы сервера.
* **`asyncio.to_thread` защищает `event loop`:** запуск синхронного или вычислительно тяжёлого кода напрямую внутри `async def` блокирует обработку всех остальных клиентов; делегирование в пул потоков полностью решает эту проблему.
* **Выбор механизма отслеживания зависит от сценария:** периодический опрос (`Polling`) прост в реализации, но создаёт избыточный сетевой трафик; `WebSocket` идеален для отображения живого прогресса в пользовательском интерфейсе; `HTTP Callback` освобождает клиента от необходимости удерживать открытое соединение при длительной обработке.
* **Redis + TTL повышает надёжность:** вынос состояния задач из памяти Python-процесса в Redis сохраняет данные при перезапуске воркеров, а установка времени жизни (`TTL = 3600`) предотвращает переполнение памяти устаревшими результатами.