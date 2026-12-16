# Kittygram

Kittygram хранит фотографии котов, год рождения, цвет и достижения.
React работает с Django REST API через Nginx. Записи хранятся в PostgreSQL,
файлы — в отдельных томах Docker. Для запуска нужен Docker с Compose v2
или новее.

## Запуск на компьютере

Из корня репозитория выполните команды ниже. Если файл `.env` уже есть,
сохраните его текущие значения, особенно пароль существующей базы.

```bash
cp .env.example .env
```

В Windows PowerShell используйте `Copy-Item .env.example .env`.
Замените `POSTGRES_PASSWORD` и `SECRET_KEY` разными случайными строками.
Для генерации каждой строки можно выполнить
`python -c "import secrets; print(secrets.token_urlsafe(48))"`.
Файл `.env` исключён из Git. Для локальной сборки Docker Hub не требуется.

```bash
docker compose up -d --build
docker compose ps -a
docker compose exec backend python manage.py createsuperuser
```

Откройте [Kittygram](http://127.0.0.1:9000/), [админку](http://127.0.0.1:9000/admin/)
или [API](http://127.0.0.1:9000/api/). Для смены порта измените
`KITTYGRAM_PORT` в `.env`. Внешним клиентам порт базы данных не публикуется.

| Сервис | Образ | Назначение |
| --- | --- | --- |
| db | postgres:13 | База и том pg_data |
| backend | kittygram_backend | Миграции, сбор статики и запуск Gunicorn |
| frontend | kittygram_frontend | Копирование сборки React в общий том static |
| gateway | kittygram_gateway | Раздача static и media, проксирование /api/ и /admin/ |

Завершение `frontend` с кодом 0 штатное. После копирования файлов их
раздаёт Nginx. Контейнер gateway подключает оба тома только для чтения.
Команда `docker compose down` останавливает проект с сохранением томов.
Не добавляйте `-v`, если нужны данные пользователей.

## Проверки

```bash
docker compose exec backend python manage.py test
docker compose exec gateway nginx -t
python deploy/smoke.py
docker build --target build -t kittygram_frontend:tests frontend
docker run --rm -e CI=true kittygram_frontend:tests npm test -- --watchAll=false --runInBand
```

Проверка `deploy/smoke.py` рассчитана на стандартный порт 9000. Она
проверяет главную страницу, маршрутизацию React, JS, CSS админки,
форму входа и ответ API на пустой пароль.

Для запуска тестов Практикума из корня проекта в Bash выполните

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt ruff==0.11.12
set -a
source .env
set +a
ruff check backend
pytest tests/test_files.py
```

Перед полным запуском `pytest` заполните `tests.yml` реальными HTTPS-адресами
Kittygram и Taski и логином Docker Hub. Эти тесты обращаются к обоим сайтам
и проверяют публичную доступность всех трёх образов.

## GitHub Actions

Если GitHub отключил автоматизацию для форка, разрешите запуск на вкладке
**Actions**. Workflow запускается при push в `main` и вручную через
**Run workflow**. Ruff и тесты Django на PostgreSQL идут параллельно с
тестом React. Затем собираются образы и проверяется работа всего проекта
через Nginx. На Docker Hub уходят те же образы с тегами SHA коммита и
`latest`. Для каждой новой версии запускайте сборку только из доверенной ветки.

В **Settings → Secrets and variables → Actions → Secrets** создайте секреты.

| Имя | Значение |
| --- | --- |
| DOCKER_USERNAME | Имя пользователя Docker Hub |
| DOCKER_PASSWORD | Токен Docker Hub с правами Read и Write |
| TELEGRAM_TOKEN | Токен бота Telegram |
| TELEGRAM_TO | ID чата, в котором бот может отправлять сообщения |
| HOST, USER | Адрес сервера и пользователь SSH, два отдельных секрета |
| SSH_KEY | Закрытый ключ пользователя для деплоя |
| SSH_KNOWN_HOSTS | Проверенная строка known_hosts для сервера |

Без пары секретов Docker Hub выполняются проверки и сборка, а публикация
пропускается с предупреждением. Для проверки Практикумом репозитории
`kittygram_backend`, `kittygram_frontend`, `kittygram_gateway` в Docker Hub
должны быть публичными. Боту нужно заранее отправить /start. После публикации
и успешного деплоя (если включён) бот присылает ссылку на запуск.
При отсутствии секретов Telegram сообщение пропускается.
После изменения секретов запустите workflow вручную для ветки `main`.

## Сервер с Taski

1. Установите Docker Compose и разрешите пользователю деплоя запуск Docker.
   Подготовьте каталог `~/kittygram` с собственным `.env` по образцу
   `.env.example`. Укажите постоянные ключ и пароль, `DEBUG=False`,
   `ALLOWED_HOSTS=localhost,127.0.0.1,ваш-домен`, `DOCKER_USERNAME` и порт
   9000. Ограничьте доступ командой `chmod 600 ~/kittygram/.env`.
2. Направьте домен Kittygram на сервер с Taski. Для системного Nginx
   добавьте отдельный виртуальный хост по образцу
   [deploy/kittygram.conf.example](deploy/kittygram.conf.example).
   Замените `kittygram.example.org` вашим доменом. Существующий блок
   Taski сохраните со своим доменом и портом. Проверьте конфигурацию
   командой `sudo nginx -t`, затем выполните `sudo systemctl reload nginx`.
   Настройте действующий TLS-сертификат для домена Kittygram.
3. После настройки SSH создайте **Variables → DEPLOY_ENABLED** со значением
   `true`. Workflow передаст на сервер только `docker-compose.production.yml`,
   скачает образы конкретного коммита и проверит доступность админки.
   Файл с паролями остаётся на сервере.

Для запуска с опубликованными образами вручную из `~/kittygram`
поместите туда `docker-compose.production.yml`, задайте `IMAGE_TAG`
и выполните

```bash
docker compose -f docker-compose.production.yml pull
docker compose -f docker-compose.production.yml up -d
```

При правке автоматизации сохраняйте идентичную копию
`.github/workflows/main.yml` в корневом файле `kittygram_workflow.yml`.
