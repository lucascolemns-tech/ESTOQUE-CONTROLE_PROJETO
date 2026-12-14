# Estoque & Pedidos

Backend de portfólio para gerenciar um catálogo e registrar pedidos sem vender unidades acima do estoque disponível.

![Prévia da documentação interativa — substitua por uma captura real de `/painel` ou `/docs`](docs/images/docs-preview-placeholder.svg)

## O projeto

O sistema permite cadastrar e consultar produtos, atualizar preços e quantidades, criar pedidos com vários produtos e consultar o histórico de compras. A interface em `/painel` usa a API na mesma origem. O PostgreSQL protege o saldo quando pedidos concorrentes tentam comprar as mesmas unidades.

Este projeto demonstra decisões de persistência e concorrência além das operações CRUD: uma compra verifica e reduz estoque em uma atualização condicional no banco, e a redução e o registro do pedido pertencem à mesma transação.

### Acessos locais

- Página de apresentação: <http://localhost:8000/>
- Painel de gerenciamento: <http://localhost:8000/painel>
- Swagger interativo: <http://localhost:8000/docs>
- Referência ReDoc: <http://localhost:8000/redoc>
- Verificação de saúde: <http://localhost:8000/health>

## Funcionalidades

- Cadastro, listagem, consulta individual e atualização parcial de produtos.
- Criação de pedidos com um ou mais produtos.
- Histórico paginado e consulta individual de pedidos.
- Redução de estoque protegida contra concorrência e rollback integral quando há falha.
- Respostas de erro consistentes, com `404` para registros ausentes, `409` para conflitos e `422` para dados inválidos.
- Seis produtos de exemplo carregados na primeira inicialização por padrão; a carga é idempotente por código.
- Painel em português para operar produtos e pedidos sem instalar um framework JavaScript.

## Tecnologias

- Python 3.15 e FastAPI
- PostgreSQL 18, SQLAlchemy 2.x, Psycopg e Alembic
- Pydantic para validação de entrada e saída
- Pytest, Ruff e Pyright
- Docker Compose e GitHub Actions
- HTML, CSS e JavaScript nativos para o painel

## Arquitetura

O projeto separa HTTP, regras de negócio e persistência. Assim, handlers ficam pequenos, e a política de estoque pode ser entendida e testada sem depender de lógica colocada na interface.

```mermaid
flowchart LR
    UI[HTML, CSS e JavaScript] -->|HTTP na mesma origem| ROUTES[Rotas FastAPI]
    CLIENT[Swagger ou cliente API] --> ROUTES
    ROUTES --> SCHEMAS[Schemas Pydantic]
    ROUTES --> SERVICES[Serviços]
    SERVICES --> REPOS[Repositórios]
    REPOS --> ORM[SQLAlchemy]
    ORM --> DB[(PostgreSQL)]
    MIGRATIONS[Alembic] --> DB
```

| Camada | Responsabilidade |
| --- | --- |
| `app/api/v1/routes/` | Receber chamadas HTTP, declarar contratos OpenAPI e delegar ao serviço apropriado. |
| `app/schemas/` | Validar payloads e descrever respostas com Pydantic. |
| `app/services/` | Aplicar regras de produtos e pedidos; definir a transação de uma compra. |
| `app/repositories/` | Executar consultas SQLAlchemy e operações de persistência. |
| `app/models/` | Mapear produtos, pedidos e itens para tabelas e restrições do PostgreSQL. |
| `app/db/` e `app/core/` | Configuração de sessão, base ORM, configurações e erros de domínio. |
| `app/static/` | Página inicial, painel e identidade visual do Swagger. |
| `migrations/` | Histórico versionado das alterações no banco via Alembic. |

## Modelo de dados

```mermaid
erDiagram
    PRODUCTS ||--o{ ORDER_ITEMS : aparece_em
    ORDERS ||--|{ ORDER_ITEMS : contem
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

`products` guarda o saldo atual e tem restrições de banco para código único, preço não negativo e estoque não negativo. `orders` registra o momento da compra. `order_items` associa produtos ao pedido, exige quantidade positiva e armazena o preço unitário praticado naquele pedido.

O preço histórico fica no item porque o preço atual do produto pode mudar depois da compra. Valores monetários usam `NUMERIC(12, 2)` e `Decimal`, e a API os serializa como texto — por exemplo, `"249.90"` — para não converter dinheiro para ponto flutuante.

## Decisões de projeto

### Atualização condicional em vez de leitura e gravação separadas

Para cada item do pedido, o repositório executa uma única instrução:

```sql
UPDATE products
SET stock_quantity = stock_quantity - :quantity
WHERE id = :product_id AND stock_quantity >= :quantity
RETURNING price;
```

A condição de saldo suficiente é avaliada no mesmo comando que reduz o estoque. Se não houver unidades suficientes, nenhuma linha é atualizada. O serviço diferencia esse caso de um ID inexistente e responde com `409 Conflict` ou `404 Not Found`, respectivamente.

No nível padrão `READ COMMITTED` do PostgreSQL, duas atualizações da mesma linha são serializadas pelo banco. Se uma delas aguarda a outra, o PostgreSQL reavalia o `WHERE` contra a versão atualizada da linha antes de aplicar a segunda alteração. Por isso, duas compras pela última unidade não conseguem ambas reduzir o saldo.

Também seria possível usar `SELECT ... FOR UPDATE`: selecionar e bloquear o produto, verificar o saldo na aplicação e então atualizar. Essa estratégia é válida, especialmente quando a decisão depende de várias leituras ou regras. Neste caso, a regra cabe no `UPDATE` condicional, que evita separar a checagem da escrita e mantém o invariante junto da alteração. Para pedidos com vários produtos, o serviço processa IDs em ordem crescente; uma ordem estável reduz a chance de deadlock entre pedidos que compartilham produtos.

### Um limite transacional para todo o pedido

`create_order` abre uma transação antes de reduzir qualquer saldo. Nela, o serviço:

1. Reduz condicionalmente o estoque de cada produto.
2. Usa os preços retornados pelo banco para montar os itens históricos.
3. Registra o pedido e os itens.
4. Confirma a transação ao sair com sucesso do bloco transacional.

Se qualquer produto estiver sem saldo ou se a gravação do pedido falhar, a exceção sai do bloco e o SQLAlchemy/PostgreSQL faz rollback. Isso reverte as reduções anteriores e impede que fique estoque reservado sem pedido correspondente.

### Interface sem regras de negócio

O painel é servido pelo próprio FastAPI e chama as rotas existentes na mesma origem. Isso evita configurar CORS ou adicionar Node.js para compilar a interface. O navegador monta os payloads e mostra respostas, mas validação, saldo disponível, transação e decisão de aceitar a compra permanecem no backend e no banco.

O formulário chama o código de produto de “Código” para facilitar o uso. O campo enviado pela API continua se chamando `sku`, sem alteração do contrato público.

## Como executar

Pré-requisitos: Docker Desktop com Docker Compose. O banco PostgreSQL é iniciado em contêiner; não é necessário instalar PostgreSQL no Windows.

No PowerShell, na pasta do projeto, crie `.env` a partir do exemplo se ainda não existir e inicie os serviços:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Se o arquivo `.env` já existir, pule o `Copy-Item`. A API aplica as migrações Alembic na inicialização e, com `SEED_DEMO_DATA=true`, inclui seis produtos de demonstração sem duplicar códigos existentes.

Para desligar a carga de exemplo, defina `SEED_DEMO_DATA=false` no `.env`. Com a API e o banco rodando, também é possível executar o script novamente:

```powershell
docker compose exec api python -m app.seed
```

## Exemplos da API

Cadastrar um teclado mecânico:

```bash
curl -X POST http://localhost:8000/api/v1/products \
  -H "Content-Type: application/json" \
  -d '{"sku":"KB-001","name":"Teclado mecânico","description":"Teclado compacto USB-C","price":"249.90","stock_quantity":18}'
```

Consultar `GET /api/v1/products`, selecionar um ID e criar um pedido:

```bash
curl -X POST http://localhost:8000/api/v1/orders \
  -H "Content-Type: application/json" \
  -d '{"items":[{"product_id":1,"quantity":1}]}'
```

O histórico está em `GET /api/v1/orders`; um pedido específico pode ser consultado em `GET /api/v1/orders/{order_id}`. O Swagger em `/docs` também traz exemplos para chamadas válidas e estoque insuficiente.

## Endpoints

| Método | Endpoint | O que faz |
| --- | --- | --- |
| `POST` | `/api/v1/products` | Cadastra um produto. |
| `GET` | `/api/v1/products` | Lista produtos com paginação. |
| `GET` | `/api/v1/products/{product_id}` | Consulta um produto. |
| `PATCH` | `/api/v1/products/{product_id}` | Atualiza parcialmente os dados do produto. |
| `POST` | `/api/v1/orders` | Cria um pedido e reduz o estoque na mesma transação. |
| `GET` | `/api/v1/orders` | Consulta o histórico paginado. |
| `GET` | `/api/v1/orders/{order_id}` | Consulta um pedido e seus itens. |

## Testes e o que eles demonstram

Os testes usam PostgreSQL real em um banco separado do banco de desenvolvimento. As regras de serviço, rotas HTTP, restrições e transações são verificadas com sessões e conexões reais; a camada de banco não é substituída por mocks.

```powershell
docker compose --profile test run --build --rm test
```

A suíte inclui:

- Testes de serviço para snapshot de preço, redução de saldo e rollback quando uma linha do pedido não tem estoque.
- Testes de integração dos endpoints, validação e respostas de erro.
- Um teste concorrente que inicia 16 compras pela última unidade: exatamente uma deve responder `201`, as outras 15 respondem `409`, o saldo final é zero e existe apenas um pedido.
- Um teste de rollback que instala temporariamente um gatilho PostgreSQL para forçar uma falha ao inserir o pedido; a resposta é `500`, o saldo volta ao valor original e nenhum pedido permanece.
- Testes do painel e dos arquivos estáticos, além da garantia de que `/painel` não aparece no schema OpenAPI.

O GitHub Actions roda Ruff, Pyright e a suíte PostgreSQL em cada push e pull request.

## Conclusões

O experimento central confirma que concorrência de estoque não deve depender de uma checagem feita apenas na aplicação. A condição `stock_quantity >= quantity` precisa participar da própria operação de escrita no banco, onde atualizações concorrentes da mesma linha são coordenadas.

A transação une a alteração do saldo ao registro comercial: ou o estoque e o pedido são persistidos juntos, ou nenhum dos dois é. O teste com falha forçada verifica esse comportamento em PostgreSQL, em vez de inferi-lo apenas pelo código.

O resultado é um backend pequeno e demonstrável em entrevista: a API continua simples de explorar, enquanto os invariantes importantes ficam explícitos nas consultas, nas restrições, nos limites transacionais e nos testes.

## Limitações conhecidas e próximos passos

- Sem autenticação ou controle de acesso; qualquer pessoa com acesso à API pode alterar o catálogo.
- Sem reservas de carrinho ou expiração; o estoque só é baixado quando o pedido é criado.
- Sem pagamento, cancelamento de pedidos ou reposição automática de estoque ao cancelar.
- Sem livro-razão de movimentações; o produto guarda apenas o saldo atual.
- Uma instância PostgreSQL, sem réplica ou failover.
- Sem paginação interativa infinita no painel; ele mostra os primeiros 100 produtos e pedidos retornados pela API.
- O teste de concorrência valida múltiplas chamadas simultâneas em um único processo de teste e uma instância PostgreSQL local.

Próximas evoluções possíveis incluem autenticação, fluxo de cancelamento com restituição de estoque, histórico de movimentações e paginação no painel.

## Licença

MIT. Consulte o arquivo [LICENSE](LICENSE).
