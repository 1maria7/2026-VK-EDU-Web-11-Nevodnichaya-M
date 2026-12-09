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

Перед запуском необходимо указать собственные значения:

- DJANGO_SECRET_KEY;
- DB_PASSWORD;
- CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY;
- CENTRIFUGO_HTTP_API_KEY.

## Локальный запуск в Linux/macOS — Bash

### 1. Создание виртуального окружения и установка зависимостей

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

REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_CACHE_DB=0
REDIS_BROKER_DB=1
REDIS_BEAT_DB=2

CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY=replace-with-your-token-secret
CENTRIFUGO_HTTP_API_KEY=replace-with-your-api-key
CENTRIFUGO_API_URL=http://127.0.0.1:8005/api/publish
CENTRIFUGO_WS_URL=ws://127.0.0.1:8005/connection/websocket

EMAIL_HOST=127.0.0.1
EMAIL_PORT=1025
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=False
DEFAULT_FROM_EMAIL=noreply@askpupkin.local
```

Замените секретный ключ и пароль на собственные значения.

Настройки базы данных должны соответствовать созданной
базе PostgreSQL и её пользователю.

При локальном запуске Django по умолчанию читает `.env.local`.

### 4. Запуск дополнительных сервисов

Для полноценной работы приложения необходимы Redis, Centrifugo и SMTP-сервер.

Их можно запустить через Docker Compose, предварительно создав .env.docker согласно инструкции из следующего раздела:

```bash
docker compose --env-file .env.docker up -d redis centrifugo maildev
```

Значения секретного ключа JWT и API-ключа Centrifugo в .env.local должны совпадать со значениями, используемыми сервером Centrifugo.

### 5. Применение миграций

```bash
python manage.py migrate
python manage.py check
```

Миграции необходимо применить перед первым запуском сайта,
чтобы создать все необходимые таблицы базы данных.

### 6. Запуск сервера

```bash
python manage.py runserver
```

Откройте: http://127.0.0.1:8000/

Для остановки сервера нажмите Ctrl+C.

### 7. Запуск фоновых задач

В отдельных терминалах с активированным виртуальным окружением запустите Celery Worker:

```bash
celery -A application worker --loglevel=info
```

И Celery Beat:

```bash
celery -A application beat --loglevel=info
```

Не следует одновременно запускать локальные и контейнерные экземпляры Celery Beat, использующие одну базу Redis для расписания.

Локальный запуск предназначен для разработки. Для запуска полной инфраструктуры проекта рекомендуется Docker Compose.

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
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_CACHE_DB=0
REDIS_BROKER_DB=1
REDIS_BEAT_DB=2

CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY=replace-with-your-token-secret
CENTRIFUGO_HTTP_API_KEY=replace-with-your-api-key
CENTRIFUGO_API_URL=http://centrifugo:8000/api/publish
CENTRIFUGO_WS_URL=ws://127.0.0.1:8005/connection/websocket

EMAIL_HOST=maildev
EMAIL_PORT=1025
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=False
DEFAULT_FROM_EMAIL=noreply@askpupkin.local
```

Замените секретные ключи и пароль на собственные значения. Внутри сети Docker Compose сервисы обращаются друг к другу по именам: db, redis, centrifugo, maildev. При этом браузер подключается к Centrifugo через опубликованный порт 8005. При первом запуске PostgreSQL автоматически создаёт пользователя и базу данных согласно указанным настройкам.

### 2. Проверка конфигурации

```bash
docker compose --env-file .env.docker config --quiet
```

Параметр --env-file .env.docker необходим для подстановки переменных окружения в docker-compose.yml. Параметр env_file внутри описания сервиса передаёт переменные окружения в контейнер, но не используется для подстановки переменных в самом файле Docker Compose. Поэтому при выполнении команд Docker Compose необходимо явно указывать --env-file .env.docker.

### 3. Сборка и запуск контейнеров

```bash
docker compose --env-file .env.docker up -d --build
```

Проверка состояния контейнеров:

```bash
docker compose --env-file .env.docker ps
```

Сервис `web` запускается после успешной проверки
работоспособности PostgreSQL и Redis.

### 4. Применение миграций и сбор статических файлов

```bash
docker compose --env-file .env.docker exec web python manage.py migrate
docker compose --env-file .env.docker exec web python manage.py collectstatic --noinput
docker compose --env-file .env.docker exec web python manage.py check
```

Миграции создают необходимые таблицы базы данных. Команда collectstatic собирает статические файлы приложений в каталог static/, из которого их отдаёт Nginx.

### 5. Проверка конфигурации Nginx

```bash
docker compose --env-file .env.docker exec nginx nginx -t
```
### 6. Открытие сайта

http://localhost/ - Основной сайт через Nginx

http://localhost/admin/ - Административная панель

http://localhost:8001/ - Django напрямую через Gunicorn

http://localhost:8081/ - Отдельное WSGI-приложение

http://localhost/sample.html - Статический HTML-документ через Nginx

http://localhost:1080/ - Интерфейс MailDev

Для полноценной работы сайта следует использовать адрес http://localhost/, поскольку Gunicorn не предназначен для отдачи статических файлов Django. Если необходимые порты уже заняты другими приложениями, предварительно освободите их.

### 7. Остановка контейнеров

```bash
docker compose --env-file .env.docker down
```
Данные сохраняются в именованных томах:

- `postgres_data` — данные PostgreSQL;
- `media_data` — загруженные аватары;
- `redis_data` — данные Redis.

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

- локальный запуск — http://localhost:8000/admin/;
- Docker Compose — http://localhost/admin/.

## ДЗ №5. Кеширование, фоновые задачи и полнотекстовый поиск

### Кеширование Popular Tags и Best Members

Для кеширования используется Redis.

Popular Tags — до 10 наиболее популярных тегов по количеству вопросов за последние 90 дней.

Best Members — до 10 пользователей с наибольшим рейтингом отдельного вопроса или ответа, опубликованного за последние 7 дней.

Время хранения кеша составляет 10 минут.

Celery Beat запускает задачи обновления каждые 5 минут:

- `questions.tasks.update_popular_tags`;
- `questions.tasks.update_best_members`.

Для хранения расписания используется RedBeat.

При отсутствии данных в кеше выполняется их вычисление и сохранение в Redis.

Базы Redis разделены по назначению:

- 0 - Кеш Django
- 1 - Брокер сообщений Celery
- 2 - Расписание RedBeat и результаты задач Celery

Проверка выполнения периодических задач:

```bash
docker compose --env-file .env.docker logs --tail=20 beat
docker compose --env-file .env.docker logs --tail=30 worker
```

### Обновление ответов в реальном времени

Для обновления ответов используется Centrifugo.

Каждый вопрос имеет отдельный канал:

```text
questions:<question_id>
```

После сохранения нового ответа запускается фоновая задача Celery, которая публикует событие через HTTP API Centrifugo.

Клиент подключается к Centrifugo через WebSocket с использованием JWT-токена.

При получении события список ответов и счётчик обновляются без полной перезагрузки страницы. При нахождении пользователя на другой странице пагинации отображается уведомление о новом ответе.

Конфигурация Centrifugo находится в файле `centrifugo.json`.

Для проверки необходимо открыть один вопрос в двух браузерных сессиях и добавить ответ в одной из них.

### Электронные уведомления

После добавления ответа автору вопроса отправляется электронное письмо.

Отправка выполняется отдельной фоновой задачей:

```text
questions.tasks.send_new_answer_email
```

Для тестирования используется MailDev.

Просмотр полученных писем:

http://localhost:1080/

### Полнотекстовый поиск

Поиск реализован средствами PostgreSQL:

- `SearchVector`;
- `SearchQuery`;
- `SearchRank`;
- GIN-индекс `question_search_idx`.

Поиск выполняется по заголовку и тексту вопроса.

Результаты сортируются по релевантности.

При вводе текста в поисковую строку выполняются AJAX-запросы и отображается выпадающий список найденных вопросов.

## ДЗ №6. Веб-серверная инфраструктура

### Gunicorn

Для запуска Django используется Gunicorn.

Конфигурация находится в файле `conf/gunicorn.py`.

Основные параметры:

```python
bind = "0.0.0.0:8001"
workers = 2
accesslog = "-"
errorlog = "-"
```

Gunicorn запускает WSGI-приложение Django:

```bash
gunicorn -c conf/gunicorn.py application.wsgi:application
```

Логи записываются в стандартные потоки вывода и доступны через Docker:

```bash
docker compose --env-file .env.docker logs --tail=20 web
```

### Отдельное WSGI-приложение

В файле `wsgi_demo.py` реализовано отдельное WSGI-приложение без использования Django.

Приложение обрабатывает GET-параметры и POST-параметры форм в формате `application/x-www-form-urlencoded`, возвращая их в формате JSON.

Запуск:

```bash
gunicorn -c conf/gunicorn.py --bind 0.0.0.0:8081 wsgi_demo:application
```

При использовании Docker Compose приложение запускается автоматически в сервисе `wsgi`.

Проверка GET-запроса:

```bash
curl "http://localhost:8081/?name=Maria&number=10"
```

Проверка POST-запроса:

```bash
curl -X POST -d "name=Maria&message=Hello" http://localhost:8081/
```

В Windows PowerShell вместо `curl` можно использовать `curl.exe`.

Также приложение предоставляет два документа для нагрузочного тестирования:

- `/sample.html` — чтение статического HTML-файла;
- `/benchmark/dynamic/` — генерация HTML-документа с текущим временем.

### Nginx

Конфигурация находится в файле `conf/nginx.conf`.

Количество строк конфигурации — 47, что соответствует ограничению задания (не более 50 строк).

Nginx выполняет следующие функции:

- отдача статических файлов из каталога `/app/static`;
- отдача загруженных изображений по URL `/uploads/`;
- приоритет обработки `/uploads/` над регулярным выражением для статических файлов;
- браузерное кеширование статических файлов на 1 сутки;
- gzip-сжатие;
- проксирование запросов к Django через upstream;
- кеширование динамического тестового документа через proxy_cache.

Статические файлы собираются командой `collectstatic`.

Загруженные изображения хранятся в томе `media_data`, который подключён к Django как `/app/media`, а к Nginx — как `/app/uploads`.

Стандартные аватары загружаются из `/static/`, пользовательские аватары — из `/uploads/avatars/`.

Максимальный размер аватара, установленный в Django, составляет 5 МБ. Для Nginx установлен предел размера тела запроса 6 МБ с учётом дополнительных данных формы.

Проверка статического документа:

```bash
curl -I http://localhost/sample.html
```

Проверка gzip:

```bash
curl -I -H "Accept-Encoding: gzip" http://localhost/static/core/css/style.css
```

Проверка проксирования:

```bash
curl -I http://localhost/
docker compose --env-file .env.docker logs --tail=15 web
```

После изменения конфигурации Nginx необходимо проверить её и применить:

```bash
docker compose --env-file .env.docker exec nginx nginx -t
docker compose --env-file .env.docker exec nginx nginx -s reload
```

### Proxy cache

Для кеширования используется публичный динамический документ `/benchmark/dynamic/`.

Время хранения ответа составляет 10 минут.

Максимальный размер дискового кеша — 10 МБ.

Персонализированные страницы Django не кешируются через proxy_cache.

Проверка кеширования:

```bash
curl -i http://localhost/benchmark/dynamic/
curl -i http://localhost/benchmark/dynamic/
curl -i "http://localhost/benchmark/dynamic/?nocache=1"
```

Состояние кеша отображается в заголовке `X-Cache-Status`:

- `MISS` — документ отсутствует в кеше, запрос передаётся Gunicorn;
- `HIT` — документ возвращается из кеша Nginx;
- `BYPASS` — запрос передаётся Gunicorn в обход кеша.

При ответе со статусом HIT временная метка внутри HTML-документа остаётся неизменной.

## Нагрузочное тестирование Nginx и Gunicorn

### Условия тестирования

Дата проведения: 09.12.2026.

- ОС: Windows, Docker Desktop.
- Nginx: 1.30.8.
- Gunicorn: 27.0.1.
- Количество воркеров Gunicorn: 2.
- Инструмент: Apache Benchmark 2.3.
- Количество запросов в каждом тесте: 10000.
- Уровень параллельности: 50.
- HTTP-метод: GET.
- Размер статического документа: 199 байт.
- Размер динамического документа: 196 байт.

Все измерения проводились последовательно внутри одной Docker-сети, без использования Keep-Alive и без запроса gzip-сжатия.

При сравнении отдачи статических файлов использовался один и тот же файл `sample.html`.

Динамический документ формировался в оперативной памяти без обращения к базе данных.

### Подготовка Apache Benchmark

Используется утилита `ab` из Docker-образа Apache:

```bash
docker pull httpd:2.4
docker run --rm httpd:2.4 ab -V
```

Название сети проекта можно узнать командой:

```bash
docker network ls
```

В данном проекте использовалась сеть:

```text
2026-vk-edu-web-11-nevodnichaya-m_default
```

При другом имени каталога проекта или Docker Compose необходимо подставить соответствующее название сети.

### 1. Статика напрямую через Nginx

```bash
docker run --rm --network 2026-vk-edu-web-11-nevodnichaya-m_default httpd:2.4 ab -n 10000 -c 50 http://nginx/sample.html
```

Результат: [01_nginx_static.txt](benchmarks/01_nginx_static.txt).

### 2. Статика напрямую через Gunicorn

```bash
docker run --rm --network 2026-vk-edu-web-11-nevodnichaya-m_default httpd:2.4 ab -n 10000 -c 50 http://wsgi:8081/sample.html
```

Результат: [02_gunicorn_static.txt](benchmarks/02_gunicorn_static.txt).

### 3. Динамика напрямую через Gunicorn

```bash
docker run --rm --network 2026-vk-edu-web-11-nevodnichaya-m_default httpd:2.4 ab -n 10000 -c 50 http://wsgi:8081/benchmark/dynamic/
```

Результат: [03_gunicorn_dynamic.txt](benchmarks/03_gunicorn_dynamic.txt).

### 4. Динамика через Nginx без кеширования

```bash
docker run --rm --network 2026-vk-edu-web-11-nevodnichaya-m_default httpd:2.4 ab -n 10000 -c 50 "http://nginx/benchmark/dynamic/?nocache=1"
```

Результат: [04_nginx_dynamic_no_cache.txt](benchmarks/04_nginx_dynamic_no_cache.txt).

### 5. Динамика через Nginx с кешированием

Перед тестированием кеш необходимо заполнить:

```bash
curl -i http://localhost/benchmark/dynamic/
curl -i http://localhost/benchmark/dynamic/
```

Необходимо убедиться, что возвращается заголовок `X-Cache-Status: HIT`.

```bash
docker run --rm --network 2026-vk-edu-web-11-nevodnichaya-m_default httpd:2.4 ab -n 10000 -c 50 http://nginx/benchmark/dynamic/
```

Результат: [05_nginx_dynamic_cache.txt](benchmarks/05_nginx_dynamic_cache.txt).

После тестирования дополнительно проверен статус HIT.

Исходный вывод всех пяти измерений сохранён в каталоге `benchmarks/` с помощью команды `Tee-Object` в PowerShell.

### Результаты измерений

1. **Статика напрямую через Nginx**
   - Размер документа — 199 байт.
   - Производительность — 610.87 запроса/сек.
   - Время тестирования — 16.370 с.
   - Среднее время запроса — 81.851 мс.

2. **Статика напрямую через Gunicorn**
   - Размер документа — 199 байт.
   - Производительность — 708.36 запроса/сек.
   - Время тестирования — 14.117 с.
   - Среднее время запроса — 70.586 мс.

3. **Динамика напрямую через Gunicorn**
   - Размер документа — 196 байт.
   - Производительность — 5162.47 запроса/сек.
   - Время тестирования — 1.937 с.
   - Среднее время запроса — 9.685 мс.

4. **Динамика через Nginx без кеширования**
   - Размер документа — 196 байт.
   - Производительность — 4791.65 запроса/сек.
   - Время тестирования — 2.087 с.
   - Среднее время запроса — 10.435 мс.

5. **Динамика через Nginx с кешированием**
   - Размер документа — 196 байт.
   - Производительность — 14754.38 запроса/сек.
   - Время тестирования — 0.678 с.
   - Среднее время запроса — 3.389 мс.

В каждом измерении выполнено 10000 запросов при уровне параллельности 50. Всего обработано 50000 запросов. Неудачных запросов не зарегистрировано ни в одном из пяти тестов.

### Анализ результатов

#### Сравнение отдачи статических документов

Коэффициент производительности Nginx относительно Gunicorn:

```text
610.87 / 708.36 = 0.86
```

В данном эксперименте Nginx не показал ускорения при отдаче статического документа.

Gunicorn оказался быстрее примерно в 1.16 раза.

#### Сравнение статического и динамического контента

Коэффициент производительности Nginx при отдаче статического документа относительно динамического WSGI-документа:

```text
610.87 / 5162.47 = 0.118
```

В данном эксперименте динамический документ через Gunicorn обрабатывался примерно в 8.45 раза быстрее статического документа через Nginx.

При сравнении двух сценариев непосредственно через Gunicorn:

```text
5162.47 / 708.36 = 7.29
```

Динамический документ обрабатывался примерно в 7.29 раза быстрее статического.

Возможной причиной полученных результатов является использование bind mount в Docker Desktop на Windows.

Статический документ требует обращения к файловой системе, тогда как простой динамический документ формируется непосредственно в оперативной памяти без обращения к базе данных.

Данная причина является предположением и не была проверена отдельным экспериментом.

#### Влияние проксирования

При проксировании динамических запросов через Nginx без кеширования производительность снизилась с 5162.47 до 4791.65 запроса в секунду, то есть примерно на 7.18%.

#### Влияние proxy_cache

Коэффициент ускорения:

```text
14754.38 / 4791.65 = 3.08
```

Использование proxy_cache увеличило пропускную способность примерно в 3.08 раза.

Среднее время запроса уменьшилось с 10.435 до 3.389 мс, то есть примерно на 67.52%.

### Заключение

Выполнены все пять нагрузочных измерений.

Наибольшая производительность в проведённом эксперименте достигнута при использовании Nginx с включённым proxy_cache.

Кеширование позволяет возвращать ранее сформированный документ без повторного обращения к Gunicorn.

Полученные результаты относятся к конкретному окружению, размерам документов, реализации WSGI-приложения и выбранным параметрам нагрузки. Они не являются универсальной оценкой производительности Nginx и Gunicorn.
