# Inventory and Orders API

A portfolio backend for managing product inventory and customer orders. It demonstrates how to prevent overselling when requests compete for the last unit, while keeping stock updates and order registration transactional.

## Tech stack

- Python 3.15 and FastAPI
- PostgreSQL 18, SQLAlchemy 2.x, and Alembic
- Pytest, Ruff, and Pyright
- Docker Compose

## Architecture

```text
HTTP request
    -> API route (validation and HTTP mapping)
    -> service (business rules and transaction boundary)
    -> repository (SQLAlchemy queries)
    -> PostgreSQL
```

Pydantic schemas validate request and response data. SQLAlchemy models describe the tables, and Alembic migrations are the source of truth for schema changes. Routes stay thin; inventory and order rules live in the service layer.

The data model has three tables:

- `products` stores each SKU, its current price, and nonnegative stock.
- `orders` stores order identity and creation time.
- `order_items` stores product, quantity, and the unit-price snapshot at purchase time. Order totals are derived from these snapshots.

## Run it

Requirements: Python 3.15 and Docker Desktop with Docker Compose. The containers provide PostgreSQL, so a local PostgreSQL installation is not needed.

1. Copy `.env.example` to `.env`. The example contains local development credentials only; change them if the service will be exposed beyond your machine.
2. Start the API and database:

   ```powershell
   docker compose up --build
   ```

3. Open the interactive API docs at <http://localhost:8000/docs>. OpenAPI JSON is available at <http://localhost:8000/openapi.json>.

Compose waits for PostgreSQL to become healthy, applies Alembic migrations, and then starts the API. The API endpoints are under `/api/v1`:

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/products` | Create a product |
| `GET` | `/products` | List products with `limit` and `offset` |
| `GET` | `/products/{product_id}` | Get one product |
| `PATCH` | `/products/{product_id}` | Update product details, price, or stock |
| `POST` | `/orders` | Place an order for one or more products |
| `GET` | `/orders` | Read order history with `limit` and `offset` |
| `GET` | `/orders/{order_id}` | Get one order |

Expected errors use the same envelope. For example, insufficient stock returns HTTP `409`:

```json
{
  "error": {
    "code": "insufficient_stock",
    "message": "There is not enough stock for product 1.",
    "details": {"product_id": 1, "requested_quantity": 1}
  }
}
```

## Run checks and tests

The tests use PostgreSQL, not SQLite or a mocked database. The `test` Compose profile starts a separate disposable test database so test cleanup cannot delete development data:

```powershell
docker compose --profile test run --build --rm test
```

The same checks run in GitHub Actions on every push and pull request: Ruff, Pyright, and the PostgreSQL-backed test suite.

## Concurrency & transactions

The overselling race occurs when two requests both read `stock_quantity = 1`, each decide that one unit is available, and both write a lower stock value or register an order. A read followed by an unconditional write is unsafe because the check and decrement are separate operations.

Order creation instead uses one conditional PostgreSQL statement for each product:

```sql
UPDATE products
SET stock_quantity = stock_quantity - :quantity
WHERE id = :product_id AND stock_quantity >= :quantity
RETURNING price;
```

The database evaluates the stock condition while updating the row. PostgreSQL serializes concurrent updates to that row; after waiting for another transaction, it rechecks the condition. With one unit available, one update returns the row and the competing update returns no row. The service maps that result to `409 Conflict`. A database check constraint also forbids negative stock.

All products are decremented in sorted ID order, then the order and its line items are inserted inside the same SQLAlchemy transaction. If any product is missing or short, or if order registration fails, the transaction rolls back every decrement. The integration suite forces an order insert failure with a PostgreSQL trigger and checks that the stock remains unchanged.

This project uses an atomic conditional `UPDATE` instead of `SELECT ... FOR UPDATE` because the invariant fits in one guarded SQL statement. It avoids a separate read/check/write window and holds row locks only for the database transaction; row-level locking would also be valid, but would require reading and checking each row after acquiring its lock. Sorting product IDs further reduces deadlock risk for orders that contain overlapping products.

## Known limitations

- No authentication or authorization; anyone who can reach the API can modify inventory and create orders.
- No cart reservations or reservation expiry.
- One PostgreSQL instance; no replication or failover.
- No payment processing, order cancellation, or stock restocking workflow.
- Product stock can be edited directly; there is no separate inventory adjustment ledger.
