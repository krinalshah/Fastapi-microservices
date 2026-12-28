# Microservice:
If your product service goes down, product-related functionality is affected.
If you change the user model, other modules may need changes.
You cannot independently scale the order service.
Every module depends on the same database structure.

![alt text](image.png)

# Each microservices has own seperated database and server.
# Run app on different port:
uvicorn app.main:app --reload --port 8001
uvicorn app.main:app --reload --port 8003
uvicorn app.main:app --reload --port 8002


9. How the API Gateway works
Instead of exposing all your internal service URLs to the frontend, expose one gateway.

For example:

Frontend endpoint  |   Internal service
========================================
/api/auth/*        |     Auth Service
/api/products/*    |     Product Service
/api/cart/*        |     Cart Service
/api/orders/*      |     Order Service


# CQRS (Command Query Responsibility Segregation) architecture using FastAPI : 
With CQRS, we separate two responsibilities:
1. Command: Changes data (create order, update order, cancel order).
2. Query: Reads data (order history, sales report, top-selling products).

We will have two separate applications:
1. Order Service – handles commands and writes to its PostgreSQL database.
2. Reporting Service – handles queries and reads from its own PostgreSQL database.
Redis Streams transfers events between them.

![alt text](<CQRS with Redis Streams Architecture.png>)


# Notes: 
- Commit & Rollback: if any data transactions issues it auto rollback to last commit. that's why commit write once in last of function.

# Code Understading:
# 1. User Service:
normal code of database, model, jwt authentication.

# 2. Product Service:
normal code of database, model
- decrypt token by python library.
- call app(user service) url and get data from it.

# 3. Order Service: (Code here Important)
(we use microservice CQRS concept here)

# File-1: 'order_model.py' -> class OutboxEvent: 
1. if order is create it commit on order, orderitem and outboxevent table commit.
2. entry also in outbox event table. (Purpose: to send data on redish.)

# File-2: 'redis_client.py' -> 
configure redis & stream.
STREAM_NAME = redis is common for all microservice. so for each microservice mention stream name to store data seperatly in redis.

# File-3: 'publisher.py' -> 
- data send to redis from 'OutboxEvent' table.
- [OutboxEvent.published == False] SENT.

# 4. Consumer / app:
- To get all the data into here to read operation of all over project.
- data comes from redis events (payload) of all microservices models.

# order_consumer.py ->understand code.