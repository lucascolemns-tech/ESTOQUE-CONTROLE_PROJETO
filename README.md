# Estoque & Pedidos

API de demonstração para cadastrar produtos e registrar pedidos sem vender unidades que não existem.

![Prévia da documentação interativa — substituir por uma captura ou GIF real de `/docs`](docs/images/docs-preview-placeholder.svg)

## O projeto

O backend oferece catálogo de produtos, controle de estoque e histórico de pedidos. O PostgreSQL protege a última unidade contra compras concorrentes com uma atualização condicional dentro da transação do pedido.

### Fluxo de um pedido

```mermaid
flowchart TD
    A[POST /api/v1/orders] --> B{Produto existe?}
    B -->|Não| C[404: produto não encontrado]
    B -->|Sim| D{UPDATE atômico: estoque >= quantidade?}
    D -->|Não| E[Rollback e resposta 409]
    D -->|Sim| F[Registrar pedido e itens]
    F --> G{Commit da transação}
    G -->|Sucesso| H[201: pedido criado]
    G -->|Falha| I[Rollback de estoque e pedido]
```

## Tecnologias

- Python 3.15 e FastAPI
- PostgreSQL 18, SQLAlchemy 2.x e Alembic
- Pytest, Ruff e Pyright
- Docker Compose

## Arquitetura

O código separa transporte HTTP, regras de negócio e acesso ao banco:

- `app/api/v1/routes/` recebe e responde às chamadas HTTP. As rotas delegam as operações aos serviços.
- `app/schemas/` define os contratos de entrada e saída e valida os dados com Pydantic.
- `app/services/` aplica as regras de produtos e pedidos. A criação de um pedido controla a transação que reduz o estoque e registra o pedido.
- `app/repositories/` concentra as consultas SQLAlchemy usadas pelos serviços.
- `app/models/` representa as tabelas `products`, `orders` e `order_items`.
- `migrations/` mantém o histórico do schema gerenciado pelo Alembic.

Essa divisão deixa as rotas pequenas e permite testar as regras de negócio sem colocar consultas SQL nos handlers.

## Como executar

Pré-requisitos: Python 3.15 e Docker Desktop com Docker Compose. O banco roda em contêiner; não precisa instalar PostgreSQL na máquina.

No PowerShell, dentro da pasta do projeto:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Abra <http://localhost:8000/> para a página inicial, <http://localhost:8000/painel> para gerenciar produtos e pedidos, <http://localhost:8000/docs> para explorar a API ou <http://localhost:8000/redoc> para consultar a referência.

Por padrão, `SEED_DEMO_DATA=true` inclui seis produtos de demonstração na inicialização, sem duplicar SKUs existentes. Para desligar os dados de exemplo, defina `SEED_DEMO_DATA=false` no `.env`. Com a API em execução, também é possível cadastrar os produtos manualmente pelo script:

```powershell
docker compose exec api python -m app.seed
```

## Exemplos rápidos

Cadastre um teclado mecânico:

```bash
curl -X POST http://localhost:8000/api/v1/products \
  -H "Content-Type: application/json" \
  -d '{"sku":"KB-001","name":"Teclado mecânico","description":"Teclado compacto USB-C","price":"249.90","stock_quantity":18}'
```

Consulte `GET /api/v1/products` e use o ID de um produto para fazer um pedido:

```bash
curl -X POST http://localhost:8000/api/v1/orders \
  -H "Content-Type: application/json" \
  -d '{"items":[{"product_id":1,"quantity":1}]}'
```

Veja o histórico em `GET /api/v1/orders`. Os preços aparecem como texto decimal, por exemplo `"249.90"`, para evitar arredondamento de ponto flutuante.

## Endpoints

| Método | Endpoint | O que faz |
| --- | --- | --- |
| `POST` | `/api/v1/products` | Cadastra um produto |
| `GET` | `/api/v1/products` | Lista produtos com paginação |
| `GET` | `/api/v1/products/{product_id}` | Consulta um produto |
| `PATCH` | `/api/v1/products/{product_id}` | Atualiza dados, preço ou estoque |
| `POST` | `/api/v1/orders` | Registra um pedido |
| `GET` | `/api/v1/orders` | Consulta o histórico de pedidos |
| `GET` | `/api/v1/orders/{order_id}` | Consulta um pedido |

## Concorrência e transações

Ao comprar uma unidade, a API executa no PostgreSQL:

```sql
UPDATE products
SET stock_quantity = stock_quantity - :quantity
WHERE id = :product_id AND stock_quantity >= :quantity
RETURNING price;
```

Se outra compra consumir o saldo enquanto esta atualização aguarda, o PostgreSQL reavalia a condição. Só a atualização que encontra saldo suficiente retorna uma linha; a outra recebe `409 Conflict`. A redução de estoque e o registro do pedido e dos itens pertencem à mesma transação. Qualquer falha desfaz todas as alterações.

A atualização condicional foi escolhida porque testa a disponibilidade e altera o estoque em uma única instrução: não há uma leitura separada entre a checagem e a redução. O próprio PostgreSQL serializa atualizações concorrentes da mesma linha e reavalia a condição após a espera pelo bloqueio. `SELECT ... FOR UPDATE` também seria válido, mas exigiria selecionar e bloquear cada produto antes de conferir e atualizar o saldo. Ele pode ser útil quando a decisão depende de várias leituras, enquanto aqui a regra cabe diretamente no `UPDATE`. Em pedidos com vários produtos, a API processa os IDs em ordem crescente para reduzir a chance de deadlock entre pedidos sobrepostos.

## Testes e verificações

Os testes usam PostgreSQL real em um banco separado. A suíte cobre serviços, endpoints, 16 compras concorrentes pela última unidade e rollback forçado por uma falha no registro do pedido:

```powershell
docker compose --profile test run --build --rm test
```

O GitHub Actions executa Ruff, Pyright e a suíte de testes em cada push e pull request.

## Limitações conhecidas

- Sem autenticação ou controle de acesso.
- Sem reserva de carrinho ou prazo de expiração.
- Uma única instância PostgreSQL, sem réplica ou failover.
- Sem pagamento, cancelamento de pedido ou livro-razão de ajustes de estoque.

## Licença

MIT. Consulte o arquivo [LICENSE](LICENSE).
