Microservice Definition
A microservice is a small, independent part of a software application that performs one specific business function.

We create microservices when an application has multiple independent business functions that can be developed, deployed, scaled, and maintained separately.

Segragtion
CQRS stands for Command Query Responsibility Segregation, a software architecture pattern that splits read operations (queries) from write operations (commands) so each can use its own model and scale independently.

There are 3 microservices

- user service
- product service
- order service


Main logic of seggration is in Order Service

1) We create Order service models
 - Order Table
 - Order Item Tabel
 - 