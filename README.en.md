# Inventory & Orders

[🇧🇷 Português](README.md) · [🇺🇸 English](README.en.md)

> A portfolio backend for managing products and orders without selling more units than are in stock.

![Visual demo of Inventory & Orders](docs/images/demo-projeto-compacto.gif)

## What it does

The API lets you create and browse products, update prices and quantities, place orders containing multiple products, and review order history. A browser-based management panel is served at `/painel`. PostgreSQL protects inventory when concurrent orders compete for the same units.

This project demonstrates persistence and concurrency decisions beyond basic CRUD: a conditional database update checks and decreases stock, while the stock change and order registration share one transaction.

### Local pages

- Landing page: <http://localhost:8000/>
- Management panel: <http://localhost:8000/painel>
- Interactive Swagger docs: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

## Features

- Create, list, retrieve, and partially update products.
- Place orders containing one or more products.
- Browse paginated order history and retrieve individual orders.
- Protect stock reductions from concurrent purchases and roll back the full transaction on failure.
- Return consistent errors: `404` for missing records, `409` for conflicts, and `422` for invalid input.
- Seed six sample products on first startup by default; seeding is idempotent by SKU.
- Use a Portuguese browser panel without adding a JavaScript build framework.

## Tech stack

- Python 3.15 and FastAPI
- PostgreSQL 18, SQLAlchemy 2.x, Psycopg, and Alembic
- Pydantic for request and response validation
- Pytest, Ruff, and Pyright
- Docker Compose and GitHub Actions
- Native HTML, CSS, and JavaScript for the management panel

## Architecture

HTTP, business rules, and persistence are separated into layers. Route handlers stay small, and the stock policy can be understood and tested independently from the interface.

```mermaid
flowchart LR
    UI[HTML, CSS, and JavaScript] -->|Same-origin HTTP| ROUTES[FastAPI routes]
    CLIENT[Swagger or API client] --> ROUTES
    ROUTES --> SCHEMAS[Pydantic schemas]
    ROUTES --> SERVICES[Services]
    SERVICES --> REPOS[Repositories]
    REPOS --> ORM[SQLAlchemy]
    ORM --> DB[(PostgreSQL)]
    MIGRATIONS[Alembic] --> DB
```

| Layer | Responsibility |
| --- | --- |
| `app/api/v1/routes/` | Receive HTTP requests, declare OpenAPI contracts, and delegate to services. |
| `app/schemas/` | Validate payloads and describe responses with Pydantic. |
| `app/services/` | Apply product and order rules and define the transaction boundary for a purchase. |
| `app/repositories/` | Run SQLAlchemy queries and persistence operations. |
| `app/models/` | Map products, orders, and order items to PostgreSQL tables and constraints. |
| `app/db/` and `app/core/` | Configure sessions, ORM base classes, settings, and domain errors. |
| `app/static/` | Landing page, management panel, and Swagger styling. |
| `migrations/` | Versioned database schema changes managed by Alembic. |

## Data model

```mermaid
erDiagram
    PRODUCTS ||--o{ ORDER_ITEMS : appears_in
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS {
        bigint id PK
        varchar sku UK
        varchar name
        numeric price
        bigint stock_quantity
    }
    ORDERS {
        bigint id PK
        timestamptz created_at
    }
    ORDER_ITEMS {
        bigint order_id PK, FK
        bigint product_id PK, FK
        bigint quantity
        numeric unit_price
    }
```

`products` stores current stock and has database constraints for unique SKUs, nonnegative prices, and nonnegative stock. `orders` records when a purchase happened. `order_items` connects products to orders, requires a positive quantity, and stores the unit price used for that order.

The historical price belongs to the order item because a product's current price may change later. Money uses `NUMERIC(12, 2)` and Python `Decimal`; the API serializes prices as strings, for example `"249.90"`, to avoid floating-point conversion.

## Design decisions

### Conditional update instead of a separate read and write

For each order item, the repository executes one statement:

```sql
UPDATE products
SET stock_quantity = stock_quantity - :quantity
WHERE id = :product_id AND stock_quantity >= :quantity
RETURNING price;
```

The sufficient-stock condition is evaluated in the same statement that decreases stock. If there are not enough units, no row is updated. The service distinguishes that case from a missing product ID and returns `409 Conflict` or `404 Not Found`, respectively.

At PostgreSQL's default `READ COMMITTED` isolation level, concurrent updates to the same row are serialized by the database. If one update waits for another, PostgreSQL rechecks the `WHERE` condition against the updated row before applying the waiting update. Therefore, two purchases for the last unit cannot both decrease stock.

`SELECT ... FOR UPDATE` is another valid option: select and lock the product, check its stock in the application, then update it. That approach is useful when a decision depends on several reads or rules. Here, the rule fits in the conditional `UPDATE`, which keeps the check and write together. For multi-product orders, the service processes product IDs in ascending order; a stable order reduces the chance of deadlocks when orders share products.

### One transaction for each order

`create_order` starts a transaction before decreasing any stock. Inside it, the service:

1. Conditionally decreases the stock of each product.
2. Uses the prices returned by PostgreSQL to build historical order items.
3. Saves the order and its items.
4. Commits when the transaction block completes successfully.

If a product is out of stock or saving the order fails, the exception leaves the transaction block and SQLAlchemy/PostgreSQL rolls back the transaction. Earlier stock reductions are undone, so inventory cannot remain reduced without a matching order.

### The interface contains no business rules

FastAPI serves the management panel, which calls the existing API routes on the same origin. This avoids CORS configuration and a separate Node.js build. The browser builds request payloads and displays responses, while validation, stock availability, transaction handling, and the decision to accept a purchase remain in the backend and database.

The panel calls the product identifier “Code” to make it easier to use. The API field remains `sku`; the public contract is unchanged.

## Run the project

Prerequisite: Docker Desktop with Docker Compose. PostgreSQL runs in a container, so you do not need to install it on Windows.

From the project folder in PowerShell, create `.env` from the example if it does not exist, then start the services:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

If `.env` already exists, skip `Copy-Item`. The API applies Alembic migrations at startup. With `SEED_DEMO_DATA=true`, it also adds six sample products without duplicating existing SKUs.

To disable sample data, set `SEED_DEMO_DATA=false` in `.env`. You can also run the seed script again while the API and database are running:

```powershell
docker compose exec api python -m app.seed
```

## API examples

Create a mechanical keyboard:

```bash
curl -X POST http://localhost:8000/api/v1/products -H "Content-Type: application/json" -d '{"sku":"KB-001","name":"Mechanical keyboard","description":"Compact USB-C keyboard","price":"249.90","stock_quantity":18}'
```

Check `GET /api/v1/products`, choose an ID, and create an order:

```bash
curl -X POST http://localhost:8000/api/v1/orders -H "Content-Type: application/json" -d '{"items":[{"product_id":1,"quantity":1}]}'
```

Order history is available at `GET /api/v1/orders`; retrieve one order at `GET /api/v1/orders/{order_id}`. Swagger at `/docs` includes examples for valid requests and insufficient stock.

## Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/v1/products` | Create a product. |
| `GET` | `/api/v1/products` | List products with pagination. |
| `GET` | `/api/v1/products/{product_id}` | Retrieve a product. |
| `PATCH` | `/api/v1/products/{product_id}` | Partially update a product. |
| `POST` | `/api/v1/orders` | Create an order and decrease stock in the same transaction. |
| `GET` | `/api/v1/orders` | Retrieve paginated order history. |
| `GET` | `/api/v1/orders/{order_id}` | Retrieve an order and its items. |

## Tests and what they verify

Tests use a real PostgreSQL instance in a database separate from development. Service rules, HTTP routes, constraints, and transactions are checked with real sessions and connections; the database layer is not replaced with mocks.

```powershell
docker compose --profile test run --build --rm test
```

The suite includes:

- Service tests for price snapshots, stock reduction, and rollback when an order item has insufficient stock.
- Endpoint integration tests for validation and error responses.
- A concurrency test that starts 16 purchases for the last unit: exactly one should return `201`, the other 15 should return `409`, final stock should be zero, and only one order should exist.
- A rollback test that temporarily installs a PostgreSQL trigger to force an order insert failure; the response is `500`, stock returns to its original value, and no order remains.
- Management-panel and static-file tests, plus a check that `/painel` is not included in the OpenAPI schema.

GitHub Actions runs Ruff, Pyright, and the PostgreSQL test suite on every push and pull request.

## Conclusions

This experiment shows why stock concurrency should not depend on a check performed only in the application. The condition `stock_quantity >= quantity` must be part of the database write, where concurrent updates to the same row are coordinated.

The transaction ties the stock change to the order record: either both are persisted together, or neither is. The forced-failure test verifies this behavior against PostgreSQL rather than relying on code inspection alone.

The result is a small backend that is easy to explore in an interview while keeping its important invariants visible in SQL, database constraints, transaction boundaries, and tests.

## Known limitations and next steps

- No authentication or access control; anyone who can reach the API can change the catalog.
- No cart reservations or expiry; stock is decremented only when an order is created.
- No payment, order cancellation, or automatic stock restoration after cancellation.
- No inventory movement ledger; products store only their current stock.
- One PostgreSQL instance, without a replica or failover.
- The panel does not provide interactive infinite pagination; it shows the first 100 products and orders returned by the API.
- The concurrency test validates simultaneous calls in one test process against one local PostgreSQL instance.

Possible next steps include authentication, cancellation with stock restoration, an inventory movement history, and panel pagination.

## License

MIT. See [LICENSE](LICENSE).
