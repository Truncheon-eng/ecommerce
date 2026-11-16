# E-commerce - учебный интернет-магазин на микросервисах

> Проект по дисциплине «Безопасность высоконагруженных систем». Цель - продемонстрировать разделение веб-приложения на независимо запускаемые компоненты, работу с БД и **Redis**, синхронные HTTP-запросы и обмен событиями через **RabbitMQ**.
>
> **Статус документа:** шаблон для промежуточной защиты. Описана реализация по ветке [`microservices`](https://github.com/Truncheon-eng/ecommerce/tree/microservices).
## Содержание

- [Назначение и возможности](#назначение-и-возможности)
- [Архитектура](#архитектура)
- [Состав компонентов](#состав-компонентов)
- [Быстрый запуск](#быстрый-запуск)
- [Основные API](#основные-api)
- [Сценарий оформления заказа](#сценарий-оформления-заказа)
- [Демонстрация RabbitMQ](#демонстрация-rabbitmq)
- [Соответствие требованиям коллоквиума](#соответствие-требованиям-коллоквиума)
- [Примеры работы и скриншоты](#примеры-работы-и-скриншоты)
- [Безопасность, ограничения и планы](#безопасность-ограничения-и-планы)
- [Материалы](#материалы) 

## Назначение-и-возможности

Веб-приложение позволяет:

- просматривать товары и категории
- добавлять товары в корзину
- изменять количество товаров
- оформлять заказы

Функциональность, изначально объединённая в одном монолитном приложении, выделена в несколько сервисов:

- `cart`
- `catalog`
- `orders`
- `orders-worker`
- `web`

Особенности архитектуры:

- самостоятельные Flask-приложения с Gunicorn для `web`, `catalog`, `cart` и `orders`;
- синхронное взаимодействие между сервисами по **HTTP** с передачей **JSON**;
- использование sqlite базы данных
- использование Redis для хранения содержимого корзины;
- RabbitMQ и отдельный Python-worker для обработки события;
- сборка и запуск всей инфраструктуры с использование Docker Compose.

## Архитектура

![Схема взаимодействия микросервисов 1](docs/diagrams/architecture-design-1.png)

**Архитектура микросервисов и сценарий с оформлением заказов**

![Схема взаимодействия микросервисов 2](docs/diagrams/architecture-design-2.png)

**Видоизмененная схема архитектуры и последовательность оформления заказов с отображением запросов**
### Основные связи

| Откуда   | Куда          | Механизм          | Назначение                                           |
| -------- | ------------- | ----------------- | ---------------------------------------------------- |
| Браузер  | Web           | HTTP              | HTML-страницы, формы, **cookie** с **Flask**-сессией |
| Web      | Catalog       | HTTP/JSON         | Информация о товарах и категориях                    |
| Web      | Cart          | HTTP/JSON         | Просмотр и изменение корзины                         |
| Web      | Orders        | HTTP/JSON         | Создание заказа и получение результата               |
| Cart     | Catalog       | HTTP/JSON         | Получение Product DTO, цены, остатка                 |
| Cart     | Redis         | Redis             | Хранение `product_id -> quantity` по `cart_id`       |
| Orders   | Cart          | HTTP/JSON         | Чтение корзины и её очистка                          |
| Orders   | orders.db     | SQLAlchemy/SQLite | Сохранение и чтение заказов                          |
| Catalog  | catalog.db    | SQLAlchemy/SQLite | Чтение товара и категорий                            |
| Orders   | RabbitMQ      | Очереди           | Публикация через очередь `order.created`             |
| RabbitMQ | Orders Worker | Очереди           | Доставка события, `basic_ack()`                      |

### Хранение данных

- **Catalog:** таблицы `products` и `categories`, отношение `Category 1:N Product`.
- **Orders:** таблицы `orders` и `order_items`, отношение `Order 1:N OrderItem`.
- **Cart:** **Redis hash object**  `cart:<cart_id>` с парами `<product_id>: <quantity>` и **TTL**.
- **Web:** не использует собственную БД; хранит идентификатор корзины и идентификатор ожидаемого заказа в подписанной **Flask**-сессии .

## Состав-компонентов

| Компонент | Стек / назначение | Доступ с хоста в текущем Compose |
|---|---|---|
| `web` | Flask, Jinja2, Flask-WTF, Gunicorn | `http://127.0.0.1:8080` |
| `catalog` | Flask, SQLAlchemy, SQLite, Gunicorn | `http://127.0.0.1:8081` |
| `cart` | Flask, Redis client, HTTP-клиент каталога, Gunicorn | `http://127.0.0.1:8082` |
| `orders` | Flask, SQLAlchemy, HTTP-клиент корзины, Pika, Gunicorn | `http://127.0.0.1:8083` |
| `orders-worker` | Python, Pika, обработка `order.created` | Внешний HTTP-порт не используется |
| `redis` | Redis 7 | `127.0.0.1:6379` |
| `rabbitmq` | RabbitMQ 4 + management UI | `http://127.0.0.1:15672` |

Все опубликованные в репозитории порты привязаны к `127.0.0.1`. Внутри сети сервисы обращаются друг к другу по доменным именам:

- `catalog:8000`,
- `cart:8000`,
- `orders:8000`,
- `rabbitmq:5672`
### Структура репозитория

```text
.
├── compose.yaml
├── services/
│   ├── web/             # HTML, Jinja2, формы и HTTP-клиенты
│   ├── catalog/         # Product, Category, catalog.db
│   ├── cart/            # Корзина в Redis, HTTP-клиент Catalog
│   ├── orders/          # Order, OrderItem, orders.db, RabbitMQ producer
│   └── orders-worker/   # Отдельный consumer событий
├── data/                # Данные SQLite (игнорируются Git)
└── docs/                # Диаграммы, примеры и материалы защиты
```


```shell
.
├── compose.yaml        # yaml-файл для развертывания преиложения
├── data                # Данные SQLite (игнорируются Git)
└── services
    ├── cart            # Корзина в Redis, HTTP-клиент Catalog
    ├── catalog         # Product, Category, catalog.db
    ├── orders          # Order, OrderItem, orders.db, RabbitMQ
    ├── orders-worker   # Отдельный consumer событий
    └── web             # HTML, Jinja2, формы и HTTP-клиенты
```
## Быстрый-запуск

### Требования

- **Docker Engine**;
- плагин **Docker Compose** (`docker compose`);
- доступ к Docker Hub для скачивания образов.

### 1. Подготовка переменных окружения

```bash
git clone -b microservices https://github.com/Truncheon-eng/ecommerce.git
cd ecommerce
cp .env.example .env   # если добавлен файл .env.example из комплекта документации
```

Необходимо заменить  все значения `REPLACE_WITH_...` в `.env` на секреты.

Для генерации `SECRET_KEY` можно использовать:
```bash
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

### 2. Сборка и запуск

```bash
mkdir -p data/catalog data/orders
docker compose up -d --build
docker compose ps -a
```

При текущем запуске контейнеры `catalog` и `orders` выполняют `flask --app wsgi:app init-db` до инициализации **Gunicorn**. 
На данном этапе каталог заполняется тестовыми товарами из `seed.py`.

> Важно: **RabbitMQ** использует docker compose `healthcheck`.

### 3. Проверка доступности

```bash
curl -i http://127.0.0.1:8080/health
curl -i http://127.0.0.1:8081/api/health
curl -i http://127.0.0.1:8082/api/health
curl -i http://127.0.0.1:8083/api/health
```

Внутренние Blueprint модули для **Catalog**, **Cart** и **Orders** имеют префикс `/api`, поэтому их **health endpoint**-ы отличаются от **endpoint**-а Web.

Для открытия приложения необходимо перейти по ссылке:**http://127.0.0.1:8080**. 
Для открытия панели RabbitMQ Management необходимо перейти по ссылке: **http://127.0.0.1:15672** (учётные данные из `.env`).

### 4. Логи и остановка

```bash
docker compose logs -f web catalog cart orders orders-worker rabbitmq
docker compose down
```

## Основные-API

### Web (HTML)

| Метод | Путь                      | Сценарий                                            |
| ----- | ------------------------- | --------------------------------------------------- |
| GET   | `/products`               | Каталог                                             |
| GET   | `/products/<id>`          | Карточка товара                                     |
| GET   | `/cart`                   | Корзина                                             |
| POST  | `/cart/items`             | Добавление/изменение количества товаров через форму |
| POST  | `/cart/items/<id>/remove` | Удаление товара                                     |
| GET   | `/orders/new`             | Форма оформления                                    |
| POST  | `/orders`                 | Оформление заказа                                   |
| GET   | `/orders/<public_id>`     | Просмотр созданного заказа                          |

### Внутренние API

| Сервис  | Метод  | Путь                                      | Результат                    |
| ------- | ------ | ----------------------------------------- | ---------------------------- |
| Catalog | GET    | `/api/products`                           | JSON со списком товаров      |
| Catalog | GET    | `/api/products/<id>`                      | JSON товара                  |
| Catalog | GET    | `/api/categories`                         | JSON категорий               |
| Cart    | GET    | `/api/carts/<cart_id>`                    | Содержимое корзины           |
| Cart    | GET    | `/api/carts/<cart_id>/count`              | Количество товаров           |
| Cart    | POST   | `/api/carts/<cart_id>/items`              | Добавление товара            |
| Cart    | PUT    | `/api/carts/<cart_id>/items/<product_id>` | Установка количества товаров |
| Cart    | DELETE | `/api/carts/<cart_id>/items/<product_id>` | Удаление позиции             |
| Cart    | DELETE | `/api/carts/<cart_id>`                    | Очистка корзины              |
| Orders  | POST   | `/api/orders`                             | Создание заказа              |
| Orders  | GET    | `/api/orders/<public_id>`                 | Получение Сведений о заказе  |

## Сценарий-оформления-заказа

![Последовательность HTTP-запросов и события RabbitMQ](docs/diagrams/checkout-sequence.png)

[Открыть векторную версию (SVG)](docs/diagrams/checkout-sequence.svg) - [Исходник Mermaid](docs/diagrams/checkout-sequence.mmd)

1. Пользователь отправляет форму `POST /orders` в сервис **Web**, сервис **Web** проверяет поля.
2. Сервис **Web** вызывает `POST /api/orders`, передавая `cart_id` и `public_id`.
3. Сервис **Orders** запрашивает содержимое корзины в сервисе **Cart**. Сервис **Cart** дополнительно получает сведения о товарах из сервиса **Catalog**.
4. Сервис **Orders** создаёт `Order` и `OrderItem` и выполняет `db.session.commit()` в `orders.db`.
5. После успешного **commit**-а сервис **Orders** пытается опубликовать событие `order.created` в **RabbitMQ**.
6. Сервис **Orders** пытается очистить корзину через Cart API, затем сервис **Web** показывает страницу созданного заказа.
7. Сервис **Orders Worker** асинхронно читает событие `orders.audit`, выводит его в лог и подтверждает получение сообщения.

## Демонстрация-RabbitMQ
В случае, если ни один сервис не запущен можно использовать следующую команду:
```shell
docker compose up -d --build
```

Если на данный момент все сервисы запущены, то и необходимо перезагрузить **RabbitMQ Manager** можно воспользоваться:
```shell
docker compose up -d rabbitmq
```

Для демонстрации необходимо сделать заказ:

- поместить необходимые товары в корзину
- заполнить форму и отправить её

![Результат оформлений заказа |413](docs/diagrams/order-approval.png)

**Результат оформления заказа**

Далее в сервисе **Orders** можно получить предупреждение о том, что было создано событие в рамках **RabbitMQ**.

![Предупреждения в логах |591](docs/diagrams/orders-logs.png)

**Warning в log-ах сервиса Orders**

![Результат оформлений заказа |591](docs/diagrams/orders-worker-logs.png)

**Warning в log-ах сервиса Orders-Worker**

![Вывод RabbitMQ](docs/diagrams/rabbitmq-manager.png)

**Вывод в RabbitMQ Manager**
## Соответствие-требованиям-коллоквиума

| Этап | Требование                                        | Состояние по ветке `microservices`                                                                    | Что показать / доделать                                                            |
| ---- | ------------------------------------------------- | ----------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| 1    | Выбор и описание проекта                          | Описывается этим README                                                                               | Назначение, главные функции, архитектура                                           |
| 2    | Запускаемые front/back, Compose, БД, кэш, брокер  | Конфигурация компонентов присутствует                                                                 | `docker compose up`, `ps`, страницы Web, API health                                |
| 2    | Hello-world / ответ-заглушка                      | Реализованы health endpoints, возвращающие `status: ok`                                               | Показать ответы или добавить буквальный Hello World при строгом требовании         |
| 3    | SQL: INSERT, DELETE, SELECT, UPDATE               | Реализованы SELECT и INSERT; полный набор CRUD в API не подтверждён                                   | Показать требуемые операции отдельно                                               |
| 3    | SQL-файл создания схемы БД                        | В коде есть `db.create_all()`, SQL-файл не обнаружен                                                  | Добавить `docs/sql/*.sql`                                                          |
| 3    | Кэш/Redis: чтение и запись                        | Redis используется для корзин; это скорее оперативное хранилище, а не классический read-through cache | Продемонстрировать `HGETALL`, `HSET`, TTL; при необходимости отдельное кэширование |
| 3    | Брокер: публикация и потребление                  | Producer и consumer реализованы                                                                       | Реальные скриншоты очереди и логи события                                          |
| 4    | Сегментация сетей + firewall + allow/deny         | Не подтверждены в текущем Compose                                                                     | Выделить сети, настроить правила и показать позитивный/негативный тест             |
| 5    | HA для БД, брокера, backup/restore, MTBF/MTTR/SLO | Не реализованы как отказоустойчивые кластеры                                                          | Подготовить отдельный стенд/сценарий к итоговой защите                             |

## Примеры-работы-и-скриншоты

| ID      | Сценарий                              | Подтверждение                            | Скриншоты / логи                                                                                                                                                                       | Статус           |
| ------- | ------------------------------------- | ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------- |
| DEMO-01 | Запуск Compose и доступность сервисов | `docker compose ps`, HTTP health         | [docs/screenshots/demo01-health-checks-1.png](docs/screenshots/demo01-health-checks-1.png), [docs/screenshots/demo01-health-checks-2.png](docs/screenshots/demo01-health-checks-2.png) | ☐ добавлен       |
| DEMO-02 | Просмотр каталога                     | Web `/products`, Catalog `/api/products` | [docs/screenshots/demo02-products.png](docs/screenshots/demo02-products.png), [docs/screenshots/demo02-api-products.png](docs/screenshots/demo02-api-products.png)                     | ☐ добавлен       |
| DEMO-03 | Добавление и изменение корзины        | HTML, Redis `HGETALL`                    | [docs/screenshots/demo03-api-carts.png](docs/screenshots/demo03-api-carts.png)                                                                                                         | ☐ добавлен       |
| DEMO-04 | Оформление заказа                     | Страница заказа, Orders DB               | [docs/screenshots/demo04-orders.png](docs/screenshots/demo04-orders.png), [docs/screenshots/demo04-order_items.png](docs/screenshots/demo04-order_items.png)                           | ☐ добавлен       |
| DEMO-05 | RabbitMQ `order.created`              | Management UI, logs worker               | [docs/diagrams/orders-logs.png](docs/diagrams/orders-logs.png), [docs/diagrams/rabbitmq_manager.png](docs/diagrams/rabbitmq_manager.png)                                               | ☐ добавлен       |
| DEMO-06 | Сетевые разрешения/запреты            | Конфигурация правил, тесты               | -                                                                                                                                                                                      | ☐ не реализовано |
| DEMO-07 | Резервное копирование/восстановление  | Backup + restore + проверка              | -                                                                                                                                                                                      | ☐ не реализовано |

## Безопасность-ограничения-и-планы

### Что ещё требуется проверить или реализовать

Исправления, которые необходимо реализовать:

- [ ] Исправить формирование URL в `services/web/app/catalog/routes.py`: сейчас к `base_url` добавляется `/`, хотя передаваемый путь уже начинается с `/` (получается `//api/...`; возможны сценарии эксплуатации **LFI**).
- [ ] Обработать `CartServiceUnavailable` и `OrdersUnavailable` в Web, чтобы непредвиденная недоступность зависимостей не приводила к необработанному HTTP 500.

Лист проверки:

- [ ] Секреты не попадают в Git; для теста используется `.env`, а не production-учётные данные.
- [ ] Доступ к внутренним API ограничен: сейчас нет полноценной service-to-service авторизации.
- [ ] Разделены Docker-сети, задокументированы allow/deny правила и их проверка.
- [ ] Добавлены SQL-схемы и продемонстрированы все операции CRUD, требуемые заданием.
- [ ] Проверены повторные HTTP-запросы, дубли сообщений и ошибки сервиса.
- [ ] Реализованы резервное копирование и восстановление БД.
- [ ] Для критичного event flow используется Outbox либо другая стратегия гарантированной публикации.
- [ ] Подготовлен отдельный стенд для HA БД и RabbitMQ, если он необходим к финальному этапу.

**Ограничения MVP:**

- SQLite без репликации
- один RabbitMQ node
- отсутствие резервирования **stock**
- сообщение `order.created` может потеряться между SQL commit и AMQP publish
- возможны повторы доставки сообщений

## Материалы

- [Исходный код: ветка microservices](https://github.com/Truncheon-eng/ecommerce/tree/microservices)
- [Исходный код: ветка main](https://github.com/Truncheon-eng/ecommerce/tree/main) 
- [Диаграммы и их векторные версии](docs/diagrams/)

---
