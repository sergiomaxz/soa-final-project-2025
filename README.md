# soa-final-project-2025

---

# 📘 API Documentation  
## Bike Ride Tracking System (SOA)

---

## 1. Загальний опис системи

**Bike Ride Tracking System** — це сервіс-орієнтована система для обліку та аналізу велосипедних поїздок, побудована за принципами **SOA та мікросервісної архітектури**.

---

## 2. Архітектура доступу до API

```
Client / AI Agent
|
v
API Gateway (NGINX)
|
+--> Ride Service
|
+--> User Service
```

📌 **Усі зовнішні клієнти звертаються виключно через API Gateway**.

---

## 3. Аутентифікація та авторизація

### 3.1 Загальні положення
Система використовує **OAuth 2.0 / OpenID Connect** для аутентифікації та авторизації користувачів і сервісів.

Тип токена: **JWT (JSON Web Token)**

### 3.2 Передача токена

Токен передається в HTTP-заголовку:

```http
Authorization: Bearer <access_token>
````

### 3.3 Scopes

| Scope        | Опис                                     |
| ------------ | ---------------------------------------- |
| `ride:write` | створення та завершення поїздок          |
| `ride:read`  | читання інформації про поїздки (опційно) |

---

## 4. User Service API

### Base path

```
/api/user
```

---

### 4.1 Отримати інформацію про користувача

**HTTP-запит**

```http
GET /api/user/{user_id}
```

**Параметри**

| Назва     | Тип     | Опис                      |
| --------- | ------- | ------------------------- |
| `user_id` | integer | Ідентифікатор користувача |

**Response 200**

```json
{
  "id": "1",
  "name": "Ivan Cyclist",
  "valid": true,
  "served_by": "<user_service_hostname>"
}
```

**Можливі помилки**

| Код | Опис                     |
| --- | ------------------------ |
| 404 | Користувача не знайдено  |
| 503 | User Service недоступний |

---

## 5. Ride Service API

### Base path

```
/api/ride
```

---

### 5.1 Створення поїздки

**HTTP-запит**

```http
POST /api/ride/create_ride
```

**Headers**

```http
Authorization: Bearer <token>
Content-Type: application/json
```

**Request body**

```json
{
  "ride_id": "ride_123",
  "user_id": 1,
  "distance_km": 12.5
}
```

**Response 200**

```json
{
  "status": "Created",
  "ride_id": "ride_123"
}
```

**Можливі помилки**

| Код | Опис                                                                          |
| --- |-------------------------------------------------------------------------------|
| 400 | Некоректні дані                                                               |
| 401 | Відсутній або невалідний токен <br/> Відсутній або недоступний публічний ключ |
| 403 | Недостатній scope                                                             |
| 503 | User Service / Ride Service недоступний                                       |


---

### 5.2 Завершення поїздки

**HTTP-запит**

```http
POST /api/ride/finish_ride
```

**Request body**

```json
{
  "ride_id": "ride_123",
  "user_id": 1,
  "distance_km": 12.5
}
```

**Response 200**

```json
{
  "status": "Accepted",
  "saga_state": "PENDING_ANALYSIS",
  "user_verified_by": "<user_service_hostname>"
}
```

**Можливі помилки**

| Код | Опис                                                                          |
| --- |-------------------------------------------------------------------------------|
| 400 | Некоректні дані                                                               |
| 401 | Відсутній або невалідний токен <br/> Відсутній або недоступний публічний ключ |
| 403 | Недостатній scope                                                             |
| 404 | Користувач не знайдений                                                       |
| 500 | Помилка транзакції БД                                                         |
| 503 | User Service / Ride Service недоступний                                       |

---

# 📙 Server Side Documentation

## 1. Server Side Архітектура

Серверна частина системи побудована на базі **контейнеризованої SOA / Microservices архітектури** з використанням Docker Compose. 

Система складається з таких компонентів:

- **API Gateway (NGINX)** — єдина точка входу
- **User Service** — керування користувачами
- **Ride Service** — керування поїздками
- **Analytics Service** — асинхронна аналітика
- **Message Broker (RabbitMQ)** — асинхронна взаємодія
- **Security Layer (Keycloak)** — OAuth2 / JWT автентифікація
- **Observability Layer** — Prometheus, Grafana, Jaeger
- **AIOps** — n8n
- **AI-Integration** — Function Calling, MCP, A2A

---

## 2. Запуск та масштабування системи

### 2.1 Запуск всієї системи

Система запускається однією командою з кореня проєкту:

```bash
docker-compose up --build
```

У результаті:

- піднімаються всі сервіси
- створюється внутрішня Docker-мережа
- автоматично конфігуруються залежності між сервісами

---

### 2.2 Масштабування сервісів

Масштабування відбувається *на рівні сервісів*.

Приклад масштабування User Service:

```bash
docker-compose up --build --scale user_service=3
```

📌 Особливості:

- NGINX автоматично балансує навантаження
- сервіс-інстанси ідентифікуються через hostname

---

## 3. Керуючі та спостережні інтерфейси

Адреси доступу (localhost):

| Інтерфейс                                             | Адреса                                           |
|-------------------------------------------------------|--------------------------------------------------|
| **API Gateway** <br/> (запити до User, Ride сервісів) | [http://localhost:8080](http://localhost:8080)   |
| **Keycloak**                                          | [http://localhost:8081](http://localhost:8081)   |
| **Prometheus**                                        | [http://localhost:9090](http://localhost:9090)   |
| **Grafana**                                           | [http://localhost:3000](http://localhost:3000)   |
| **n8n**                                               | [http://localhost:5678](http://localhost:5678)   |
| **Jaeger UI**                                         | [http://localhost:16686](http://localhost:16686) |
| **RabbitMQ UI**                                       | [http://localhost:15672](http://localhost:15672) |

---

## 4. Analytics Service (Async API)

### 4.1 Тип взаємодії

- **Асинхронна**
- **Event-driven**
- Через **RabbitMQ**

---

### 4.2 Подія `ride.finished`

**Queue**

```
ride_finished_queue
```

**Payload**

```json
{
  "type": "ride.finished",
  "data": {
    "ride_id": "ride_123",
    "user_id": 1,
    "distance_km": 12.5,
    "simulate_error": false
  }
}
```

---

### 4.3 Компенсаційна подія (SAGA)

**Queue**

```
ride_compensations
```

**Payload**

```json
{
  "ride_id": "ride_123",
  "reason": "Analytics Validation Failed"
}
```

📌 Використовується для rollback-логіки у разі помилки аналітики.

---

## 5. Службові endpoints (Observability)

### 5.1 Health check

```http
GET /health
```

**Response**

```json
{
  "status": "ok",
  "service": "<service_name>"
}
```

---

### 5.2 Метрики Prometheus

```http
GET /metrics
```

📌 Використовується Prometheus для збору:

- latency (p50, p95, p99)
- error rate 
- throughput (rps)

---

## 6. AI-компоненти та їх запуск

AI-агенти (Function Calling, MCP, A2A):

* працюють **з тим самим API**
* виступають як **інтелектуальні клієнти**

Вони **не мають прямого доступу до внутрішніх сервісів**, лише через API Gateway.

---

### Запуск AI-агентів

#### Function Calling Agent

```bash
python task1_agent.py
```

- бере токен з `.env`
- виконує HTTP-запити через Gateway 
- працює синхронно

---

#### MCP Agent

```bash
python task2_mcp.py
```

- запускає MCP-сервер
- створює стандартизований інтерфейс між API та LLM/AI агентом

Для дослідження функціональних можливостей сервера, один з варіантів є використання:

```bash
npx @modelcontextprotocol/inspector python task2_mcp.py
```

---

#### A2A Agent

```bash
python task3_a2a.py
```

- ініціює дії без прямого виклику користувача 
- може емулювати користувацьку поведінку
