# 🛒 E-commerce API

**Português** · [English](README.en.md)

API REST modular para e-commerce construída com **FastAPI**, **PostgreSQL** e **Redis**, pensada para ser escalável, segura e fácil de manter.

## 🔗 Teste agora

| | |
|---|---|
| **Demo online** | https://ecommerce-api-xqji.onrender.com/docs |
| **Admin** | `admin@demo.com` / `Admin@1234` |
| **Cliente** | `cliente@demo.com` / `Cliente@1234` |

1. Abra o link da demo e clique em **Authorize**.
2. Digite o e-mail em `username` e a senha (deixe `client_id` e `client_secret` em branco).
3. Use qualquer endpoint com **Try it out → Execute**.

> A demo roda no plano gratuito do Render: a primeira requisição depois de um tempo parado pode levar até 1 minuto.

📘 Passo a passo completo: [Manual do projeto](docs/MANUAL.md)

<p align="center">
  <img src="docs/images/02-swagger.png" alt="Documentação interativa (Swagger)" width="49%">
  <img src="docs/images/03-authorize.png" alt="Login pelo botão Authorize" width="49%">
</p>
<p align="center">
  <img src="docs/images/04-criar-pedido.png" alt="Criando um pedido" width="49%">
  <img src="docs/images/01-pagina-inicial.png" alt="Página inicial da API" width="49%">
</p>

---

## 📑 Sumário

- [Funcionalidades](#-funcionalidades)
- [Tecnologias](#-tecnologias)
- [Arquitetura](#️-arquitetura)
- [Como executar](#️-como-executar)
- [Variáveis de ambiente](#-variáveis-de-ambiente)
- [Autenticação e perfis](#-autenticação-e-perfis)
- [Endpoints](#-endpoints)
- [Fluxo de pedidos](#-fluxo-de-pedidos)
- [Erros](#-erros)
- [Testes e qualidade](#-testes-e-qualidade)
- [Deploy no Render](#️-deploy-no-render)
- [Migrações de banco](#️-migrações-de-banco)
- [Decisões de arquitetura](#-decisões-de-arquitetura)

---

## 📦 Funcionalidades

- ✅ Autenticação JWT com *access token* e *refresh token* (tipos validados)
- ✅ Limite de tentativas de login por IP + e-mail (Redis)
- ✅ Perfis de **cliente** e **administrador**, com contas de demonstração prontas
- ✅ Login direto pelo botão **Authorize** do Swagger (OAuth2 password flow)
- ✅ Catálogo público com paginação, busca e ordenação
- ✅ Gestão de produtos e estoque restrita a administradores
- ✅ Criação de pedido em **transação atômica** com bloqueio de linha (sem venda acima do estoque, mesmo com acessos simultâneos)
- ✅ Fluxo de status validado e cancelamento com devolução ao estoque
- ✅ Valores monetários em `Decimal` / `NUMERIC(12,2)` (sem erros de arredondamento)
- ✅ Migrações de banco com Alembic
- ✅ *Health check* do banco e do Redis
- ✅ Página inicial com status da API e documentação OpenAPI (Swagger e ReDoc)
- ✅ Testes automatizados e CI no GitHub Actions

---

## 🚀 Tecnologias

| Tecnologia | Uso |
|---|---|
| **FastAPI** | Framework REST assíncrono |
| **PostgreSQL 16** | Banco de dados relacional |
| **Redis 7** | Limite de tentativas de login (e base para filas/cache futuros) |
| **SQLAlchemy 2 (async)** | ORM assíncrono |
| **Alembic** | Migrações de schema |
| **Pydantic v2** | Validação de dados e configurações |
| **PyJWT + bcrypt** | Tokens JWT e hash de senhas |
| **Docker / Docker Compose** | Containers |
| **Pytest + Ruff** | Testes e lint |

---

## 🏗️ Arquitetura

Cada domínio (auth, products, orders) é isolado em seu próprio módulo, com **models**, **schemas**, **service** (regras de negócio) e **routes** (camada HTTP).

```
ecommerce-api/
├── app/
│   ├── core/
│   │   ├── config.py        # Configurações (Pydantic Settings)
│   │   ├── database.py      # Engine e sessão assíncronas do SQLAlchemy
│   │   ├── deps.py          # Dependências: usuário atual, admin
│   │   ├── exceptions.py    # Erros de domínio e handlers globais
│   │   ├── models.py        # Mixins (UUID, timestamps)
│   │   ├── rate_limit.py    # Limite de tentativas via Redis
│   │   ├── redis.py         # Cliente Redis
│   │   └── security.py      # JWT e hash de senha
│   ├── services/
│   │   ├── auth/            # Cadastro, login, refresh, /me
│   │   ├── products/        # Catálogo e estoque
│   │   └── orders/          # Pedidos e ciclo de vida
│   ├── scripts/
│   │   ├── create_admin.py  # Cria ou promove um administrador
│   │   └── seed.py          # Dados de demonstração (admin, cliente, produtos)
│   ├── static/              # Página inicial
│   ├── models.py            # Registro de todos os models (Alembic)
│   └── main.py              # Aplicação FastAPI
├── migrations/              # Migrações Alembic
├── docs/                    # Manual e capturas de tela
├── tests/                   # Testes automatizados
├── .github/workflows/ci.yml # Lint + testes
├── Dockerfile
├── docker-compose.yml           # Base (produção)
├── docker-compose.override.yml  # Ajustes de desenvolvimento (reload, portas)
├── docker-entrypoint.sh         # Migrações, dados de demo e início da API
└── render.yaml                  # Deploy no Render (Blueprint)
```

---

## ⚙️ Como executar

### Com Docker (recomendado)

Pré-requisitos: Docker e Docker Compose.

```bash
git clone https://github.com/AllanTrautm4nn/ecommerce-api.git
cd ecommerce-api

cp .env.example .env
# Gere uma chave e coloque em SECRET_KEY no .env:
python -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up --build
```

As migrações são aplicadas automaticamente ao subir o container. Com `SEED_DEMO_DATA=true` (padrão do `.env.example`), também são criados o admin e o cliente de demonstração e 10 produtos de exemplo.

- Página inicial: http://localhost:8000
- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

Criar um administrador próprio ou recarregar os dados de demonstração:

```bash
docker compose exec api python -m app.scripts.create_admin --email admin@loja.com --name "Admin"
docker compose exec api python -m app.scripts.seed
```

Para produção, use apenas o arquivo base (sem *reload* e sem expor banco/Redis):

```bash
docker compose -f docker-compose.yml up -d --build
```

### Sem Docker

Pré-requisitos: Python 3.12+, PostgreSQL e Redis em execução.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env                 # ajuste DATABASE_URL/REDIS_URL para localhost e defina SECRET_KEY
alembic upgrade head
python -m app.scripts.seed           # opcional: dados de demonstração
uvicorn app.main:app --reload
```

---

## 🔧 Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `DATABASE_URL` | — (obrigatória) | URL do PostgreSQL (`postgresql+asyncpg://...`) |
| `REDIS_URL` | `redis://localhost:6379/0` | URL do Redis |
| `SECRET_KEY` | — (obrigatória) | Chave de assinatura do JWT, **mínimo 32 caracteres** |
| `ENVIRONMENT` | `development` | `development`, `test` ou `production` |
| `DB_ECHO` | `false` | Exibe o SQL gerado no log |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Validade do access token |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Validade do refresh token |
| `CORS_ORIGINS` | `[]` | Lista JSON de origens permitidas, ex.: `["http://localhost:3000"]` |
| `RATE_LIMIT_ENABLED` | `true` | Liga/desliga o limite de login |
| `LOGIN_RATE_LIMIT_ATTEMPTS` | `5` | Tentativas permitidas por janela |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | `60` | Duração da janela, em segundos |
| `SEED_DEMO_DATA` | `false` | Cria contas e produtos de demonstração ao iniciar (Docker) |
| `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` | `admin@demo.com` / `Admin@1234` | Conta admin de demonstração |
| `DEMO_CUSTOMER_EMAIL` / `DEMO_CUSTOMER_PASSWORD` | `cliente@demo.com` / `Cliente@1234` | Conta cliente de demonstração |

A aplicação não inicia se `SECRET_KEY` estiver ausente, curta ou com o valor de exemplo. URLs no formato `postgres://` ou `postgresql://` (como as do Render) são convertidas automaticamente para o driver `asyncpg`.

---

## 🔐 Autenticação e perfis

1. `POST /auth/register` cria uma conta de **cliente**.
2. `POST /auth/login` devolve `access_token` e `refresh_token`.
3. Envie o access token no cabeçalho `Authorization: Bearer <token>`. No Swagger, basta clicar em **Authorize** e informar e-mail (campo `username`) e senha: o token é obtido e enviado automaticamente.
4. Quando expirar, use `POST /auth/refresh` com o refresh token.

**Regras de senha:** 8 a 72 caracteres, com letras e ao menos um número ou símbolo.

**Administradores** são criados pelo script `app.scripts.create_admin` (não há cadastro público de admin).

| Ação | Público | Cliente | Admin |
|---|:-:|:-:|:-:|
| Ver catálogo | ✅ | ✅ | ✅ |
| Criar/editar produtos e estoque | | | ✅ |
| Criar pedido, ver e cancelar os próprios pedidos | | ✅ | ✅ |
| Ver todos os pedidos e alterar status | | | ✅ |

---

## 🔌 Endpoints

### Auth
| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| POST | `/auth/register` | Público | Cria usuário |
| POST | `/auth/login` | Público | Login (JSON) e emissão de tokens |
| POST | `/auth/token` | Público | Login por formulário (usado pelo botão Authorize) |
| POST | `/auth/refresh` | Público | Renova os tokens |
| GET | `/auth/me` | Autenticado | Dados do usuário logado |

### Produtos
| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/products` | Público | Lista paginada (`page`, `page_size`, `search`, `sort`) |
| GET | `/products/{id}` | Público | Detalhe de um produto ativo |
| POST | `/products` | Admin | Cria produto |
| PATCH | `/products/{id}` | Admin | Atualiza produto (`is_active=false` oculta do catálogo) |
| PATCH | `/products/{id}/stock` | Admin | Soma (positivo) ou retira (negativo) do estoque |

Valores de `sort`: `name`, `price`, `created_at` (prefixe com `-` para ordem decrescente, ex.: `-price`).

### Pedidos
| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| POST | `/orders` | Autenticado | Cria pedido e reserva estoque |
| GET | `/orders` | Autenticado | Lista os próprios pedidos (admin vê todos); filtro `status` |
| GET | `/orders/{id}` | Autenticado | Detalhe do pedido |
| POST | `/orders/{id}/cancel` | Dono do pedido | Cancela pedido pendente e devolve o estoque |
| PATCH | `/orders/{id}/status` | Admin | Altera o status seguindo o fluxo permitido |

### Sistema
| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Página inicial com status |
| GET | `/health` | Verifica banco e Redis (HTTP 503 se o banco estiver fora) |

### Exemplo

```bash
# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "maria@example.com", "password": "S3nha-forte"}'

# Criar pedido
curl -X POST http://localhost:8000/orders \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"items": [{"product_id": "<uuid>", "quantity": 2}]}'
```

Valores monetários são retornados como texto com duas casas decimais (ex.: `"59.90"`) para preservar a precisão.

---

## 🔄 Fluxo de pedidos

```
pending ──► confirmed ──► shipped ──► delivered
   │            │
   └────────────┴──► cancelled  (estoque devolvido)
```

- O cliente pode cancelar enquanto o pedido está `pending`.
- O admin pode cancelar enquanto está `pending` ou `confirmed`.
- Transições fora desse fluxo retornam **422**.
- Itens repetidos do mesmo produto são somados em uma única linha.
- O nome e o preço do produto são copiados para o pedido, preservando o histórico.

---

## ❗ Erros

Todas as respostas de erro seguem o formato:

```json
{ "detail": "Mensagem descritiva" }
```

| Código | Quando |
|---|---|
| 401 | Token ausente, inválido ou expirado; credenciais inválidas |
| 403 | Usuário sem permissão (ex.: cliente em rota de admin) ou inativo |
| 404 | Recurso inexistente (ou pedido de outro usuário) |
| 409 | E-mail já cadastrado |
| 422 | Dados inválidos ou regra de negócio violada (estoque insuficiente, transição de status inválida) |
| 429 | Muitas tentativas de login |
| 500 | Erro inesperado (detalhes ficam apenas no log) |

---

## 🧪 Testes e qualidade

```bash
pip install -r requirements-dev.txt
pytest                 # usa SQLite temporário, sem dependências externas
ruff check . && ruff format --check .
```

Para rodar os testes no PostgreSQL:

```bash
TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ecommerce_test pytest
```

O workflow `.github/workflows/ci.yml` executa lint e testes a cada push e pull request.

---

## ☁️ Deploy no Render

O arquivo `render.yaml` cria tudo de uma vez no plano gratuito: a API (Docker), o PostgreSQL e o Redis (Key Value).

1. Suba o código para o GitHub.
2. No Render: **New → Blueprint**, escolha o repositório e confirme.
3. Aguarde o build. A `SECRET_KEY` é gerada automaticamente, as migrações rodam e os dados de demonstração são criados.

O passo a passo detalhado (incluindo como substituir um serviço antigo) está no [Manual](docs/MANUAL.md#10-publicando-no-render).

---

## 🗄️ Migrações de banco

O schema é versionado com Alembic (não é mais criado automaticamente pela aplicação).

```bash
alembic upgrade head                              # aplica as migrações
alembic revision --autogenerate -m "descrição"    # gera nova migração após alterar models
alembic downgrade -1                              # desfaz a última
```

> **Banco já existente da versão 1.0:** o schema mudou (tipos monetários, chaves estrangeiras, novas colunas). Em ambiente de demonstração, o mais simples é recriar o banco e rodar `alembic upgrade head`.

---

## 🧠 Decisões de arquitetura

**Por que módulos por domínio?**
Cada domínio evolui de forma independente. Adicionar um novo (ex.: pagamentos) não exige alterar os existentes. A separação entre `routes` (HTTP) e `service` (regras) facilita testes e reuso.

**Por que PostgreSQL + Redis?**
O PostgreSQL guarda os dados relacionais persistentes. O Redis controla o limite de tentativas de login e já está pronto para filas assíncronas (ex.: e-mails de confirmação). Se o Redis cair, o limite é ignorado em vez de bloquear todos os logins.

**Por que transação com `SELECT ... FOR UPDATE`?**
Criar o pedido e baixar o estoque precisam acontecer juntos. O bloqueio de linha impede que dois pedidos simultâneos vendam a mesma unidade; os produtos são bloqueados sempre na mesma ordem para evitar *deadlocks*.

**Por que `Decimal` em vez de `float`?**
`float` acumula erros de arredondamento (`0.1 + 0.2 != 0.3`). Dinheiro é armazenado como `NUMERIC(12,2)` e calculado com `Decimal`.

**Por que SQLAlchemy assíncrono?**
O FastAPI é assíncrono; um ORM síncrono bloquearia o *event loop*.

---

## 👨‍💻 Autor

**Allan Trautmann**
[GitHub](https://github.com/AllanTrautm4nn) · [LinkedIn](#)

---

## 📄 Licença

MIT
