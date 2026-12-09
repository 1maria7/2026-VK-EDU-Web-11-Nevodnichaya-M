# 2026-VK-EDU-Web-11-Nevodnichaya-M

# AskPupkin

Django-проект на основе статической вёрстки дз1.

Реализованы представления, именованные маршруты, наследование шаблонов,
подшаблоны и пагинация списков вопросов.
Для локального запуска:
- Python 3.13;
- pip и venv.
- PostgreSQL 17.

Для запуска в контейнере:
- Docker;
- Docker Compose.

## Настройки окружения

В репозитории находится файл `.env.example`, содержащий
необходимые переменные окружения и примеры значений.

Используются два отдельных файла:

- `.env.local` — для локального запуска Django;
- `.env.docker` — для запуска через Docker Compose.

Оба файла исключены из Git.

Перед запуском необходимо указать собственные значения
`DJANGO_SECRET_KEY` и `DB_PASSWORD`.

## Локальный запуск в Linux/macOS — Bash

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```
### 2. Настройка PostgreSQL

Установите и запустите PostgreSQL 17.

Подключитесь к PostgreSQL от имени администратора:

```bash
psql -U postgres -d postgres
```

Если используется другая административная роль PostgreSQL,
укажите её вместо `postgres`.

Создайте пользователя и базу данных:

```sql
CREATE USER askpupkin_user WITH PASSWORD 'your_database_password';
CREATE DATABASE askpupkin_db OWNER askpupkin_user;
```

Выйдите из psql командой `\q`.

Если пользователь и база данных уже существуют,
используйте их текущие настройки.

### 3. Создание файла .env.local

```bash
cp .env.example .env.local
```

Пример содержимого `.env.local`:

```dotenv
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=replace-with-your-secret-key
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=askpupkin_db
DB_USER=askpupkin_user
DB_PASSWORD=your_database_password
DB_HOST=127.0.0.1
DB_PORT=5432
```

Замените секретный ключ и пароль на собственные значения.

Настройки базы данных должны соответствовать созданной
базе PostgreSQL и её пользователю.

При локальном запуске Django по умолчанию читает `.env.local`.

### 4. Применение миграций

```bash
python manage.py migrate
python manage.py check
```

Миграции необходимо применить перед первым запуском сайта,
чтобы создать все необходимые таблицы базы данных.

### 5. Запуск сервера

```bash
python manage.py runserver
```

Откройте: http://127.0.0.1:8000/

Для остановки сервера нажмите Ctrl+C.

## Запуск через Docker Compose

Для данного способа устанавливать Python и PostgreSQL локально
не требуется. Django и PostgreSQL запускаются в отдельных
контейнерах.

### 1. Создание файла .env.docker

```bash
cp .env.example .env.docker
```

Пример содержимого `.env.docker`:

```dotenv
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=replace-with-your-secret-key
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=askpupkin_db
DB_USER=askpupkin_user
DB_PASSWORD=your_database_password
DB_HOST=db
DB_PORT=5432
```

Замените секретный ключ и пароль на собственные значения.

В отличие от локального запуска, `DB_HOST=db` указывает
на сервис PostgreSQL внутри сети Docker Compose.

При первом запуске PostgreSQL автоматически создаёт
пользователя и базу данных согласно указанным настройкам.

### 2. Проверка конфигурации

```bash
docker compose --env-file .env.docker config --quiet
```

Параметр `--env-file .env.docker` необходим для подстановки
переменных `${DB_NAME}`, `${DB_USER}` и `${DB_PASSWORD}`
в `docker-compose.yml`.

Параметр `env_file` внутри описания сервиса передаёт переменные
окружения в контейнер, но не используется для подстановки
переменных в самом файле Docker Compose.

Поэтому при выполнении команд Docker Compose необходимо
явно указывать `--env-file .env.docker`.

### 3. Сборка и запуск контейнеров

```bash
docker compose --env-file .env.docker up -d --build
```

Проверка состояния контейнеров:

```bash
docker compose --env-file .env.docker ps
```

Сервис `web` запускается после успешной проверки
работоспособности PostgreSQL.

### 4. Применение миграций

Перед первым открытием сайта обязательно выполните:

```bash
docker compose --env-file .env.docker exec web python manage.py migrate
docker compose --env-file .env.docker exec web python manage.py check
```

Без применения миграций необходимые таблицы базы данных
не будут созданы.

### 5. Открытие сайта

Откройте: http://localhost:8000/

Если порт 8000 уже занят локальным сервером Django,
предварительно остановите его.

### 6. Остановка контейнеров

```bash
docker compose --env-file .env.docker down
```

Данные PostgreSQL и загруженные аватарки сохраняются
в именованных томах `postgres_data` и `media_data`.

Не используйте `down -v`, если необходимо сохранить данные.

При повторном запуске используйте существующий файл
`.env.docker`.

Изменение пароля в файле окружения не изменяет пароль
пользователя в уже инициализированной базе PostgreSQL.

## Заполнение базы тестовыми данными

После применения миграций можно заполнить базу тестовыми
данными с помощью команды `fill_db`.

При локальном запуске:

```bash
python manage.py fill_db 10
```

При запуске через Docker:

```bash
docker compose --env-file .env.docker exec web python manage.py fill_db 10
```

Команда принимает параметр `ratio` и создаёт:

- `ratio` пользователей и профилей;
- `ratio` тегов;
- `ratio * 10` вопросов;
- `ratio * 100` ответов;
- оценки вопросов и ответов.

Минимальное допустимое значение `ratio` — 2.

Для генерации большого объёма данных можно использовать
значение 10000 вместо 10.

Заполнение базы тестовыми данными не является обязательным
для запуска приложения.

Повторное выполнение команды добавляет новые тестовые данные.

Сгенерированные пользователи не имеют действующих паролей.
Для проверки авторизации необходимо зарегистрировать аккаунт
через интерфейс сайта.

## Административная панель

Для доступа к административной панели необходимо создать
суперпользователя.

При локальном запуске:

```bash
python manage.py createsuperuser
```

При запуске через Docker:

```bash
docker compose --env-file .env.docker exec web python manage.py createsuperuser
```

Административная панель доступна по адресу:

http://localhost:8000/admin/