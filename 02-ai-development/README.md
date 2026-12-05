# Композиционный анализ программного обеспечения (SCA)

Учебная работа по дисциплине «Организационно-правовые основы разработки ПО и программно-информационных систем». МАИ, 1-й курс магистратуры, группа М3О-108СВ-26.

В работе используется консольный список задач на Python 3.12. По установленным пакетам приложения формируется SBOM (Software Bill of Materials) в формате CycloneDX JSON. Dependency-Track принимает этот файл и сопоставляет компоненты с данными об известных уязвимостях. Учебный стенд хранит данные в PostgreSQL, а консольное приложение хранит задачи в локальном JSON-файле.

## 1. Запуск Dependency-Track и первый вход

Понадобятся Docker Desktop с Docker Compose v2 или новее и доступ к интернету для загрузки образов и данных об уязвимостях. Для одного API-сервера документация указывает 2 ГБ ОЗУ как минимум и 8 ГБ как рекомендуемый объём. Учтите дополнительную память для PostgreSQL и веб-интерфейса.

Откройте PowerShell в каталоге проекта. После запуска Docker Desktop выполните команды ниже.

```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs -f dtrack-apiserver
```

Compose сначала запускает PostgreSQL и ждёт, пока база начнёт принимать подключения. Затем Dependency-Track создаёт схему базы и начальные учётные записи. Для выхода из просмотра журнала нажмите `Ctrl+C`.

1. После инициализации API откройте [http://localhost:8090](http://localhost:8090). Браузер обращается к API по адресу `http://localhost:8081`.
2. При первом входе используйте имя пользователя `admin` и пароль `admin`. Задайте новый пароль по запросу интерфейса.
3. Дождитесь первичной синхронизации источников уязвимостей. Она может занять 10–30 минут или дольше, а ход работы виден в журнале API.

Оба порта доступны с локального компьютера. Для учебного запуска Compose использует заданный в конфигурации пароль базы. Если хотите использовать свой пароль, перед первым запуском задайте `DTRACK_DB_PASSWORD` в окружении PowerShell либо в локальном файле `.env`. Логин `admin` относится к веб-интерфейсу Dependency-Track.

После работы выполните `docker compose down`. Именованные тома сохранят данные PostgreSQL и Dependency-Track для следующего запуска.

## 2. Установка и запуск приложения

В PowerShell из каталога проекта выполните команды для создания окружения приложения и установки его зависимостей.

```powershell
py -3.12 -m venv .venv-app
.\.venv-app\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-app\Scripts\python.exe tasks.py --help
```

`click` обрабатывает команды и аргументы, `rich` выводит таблицу, `python-dateutil` разбирает дату срока выполнения. Срок можно оставить пустым, опустив `--due`.

```powershell
.\.venv-app\Scripts\python.exe tasks.py add "Подготовить отчёт" --due 2026-12-10
.\.venv-app\Scripts\python.exe tasks.py list
.\.venv-app\Scripts\python.exe tasks.py done 1
.\.venv-app\Scripts\python.exe tasks.py delete 1
```

Команды `done` и `delete` принимают ID из таблицы. В примере `1` соответствует первой задаче в новом файле. По умолчанию `tasks.json` создаётся в текущем каталоге при первом добавлении. Чтобы использовать другой файл, укажите `--file` перед командой, например `tasks.py --file demo.json list`.

## 3. Автоматизированные тесты

```powershell
.\.venv-app\Scripts\python.exe -m unittest -v
```

Тесты вызывают команды через `CliRunner` и используют временные файлы. Они проверяют пустой список, добавление, просмотр, завершение и удаление задачи, а также обработку ошибочных дат, пустых названий и неизвестных ID.

## 4. Генерация SBOM и загрузка в Dependency-Track

После установки пакетов приложения создайте второе окружение для `cyclonedx-py`. Команда `environment` запускается из `.venv-sbom` и читает метаданные пакетов через интерпретатор из `.venv-app`.

```powershell
py -3.12 -m venv .venv-sbom
.\.venv-sbom\Scripts\python.exe -m pip install cyclonedx-bom==7.2.2
.\.venv-sbom\Scripts\cyclonedx-py.exe environment .\.venv-app\Scripts\python.exe --sv 1.6 --of JSON -o sbom.json
```

В `sbom.json` будут прямые и транзитивные зависимости приложения. В файле также может присутствовать `pip`, установленный при создании `.venv-app`. Генератор и его зависимости установлены в `.venv-sbom`. Список компонентов можно проверить в PowerShell.

```powershell
(Get-Content -Raw -Encoding UTF8 sbom.json | ConvertFrom-Json).components |
    Select-Object name, version
```

Для анализа создайте в разделе **Projects** проект `Учёт задач` с версией `1.0`. Откройте проект, выберите **Upload BOM** и загрузите `sbom.json`. После обработки состав пакетов появится на вкладке **Components**. Найденные уязвимости можно открыть на вкладке **Audit Vulnerabilities**.

## Официальная документация

- [Dependency-Track 4.14 и Docker Compose](https://docs.dependencytrack.org/getting-started/deploy-docker/)
- [Первый запуск Dependency-Track](https://docs.dependencytrack.org/getting-started/initial-startup/)
- [Docker Compose](https://docs.docker.com/compose/)
- [Образ PostgreSQL](https://hub.docker.com/_/postgres)
- [Python 3.12 и venv](https://docs.python.org/3.12/library/venv.html)
- [Python и unittest](https://docs.python.org/3.12/library/unittest.html)
- [Click](https://click.palletsprojects.com/)
- [Rich](https://rich.readthedocs.io/)
- [python-dateutil](https://dateutil.readthedocs.io/)
- [CycloneDX для Python и команды cyclonedx-py](https://cyclonedx-bom-tool.readthedocs.io/en/v7.2.2/usage.html)
- [Спецификация CycloneDX 1.6 JSON](https://cyclonedx.org/docs/1.6/json/)
