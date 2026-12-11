# 📘 Manual do projeto: E-commerce API

Este manual explica o que é o projeto, como ele funciona e como testá-lo passo a passo, tanto no seu computador quanto na versão publicada no Render. Não é preciso ter experiência com terminal ou Docker: cada comando está escrito por extenso.

---

## Sumário

1. [O que é o projeto](#1-o-que-é-o-projeto)
2. [Como funciona](#2-como-funciona)
3. [O que você precisa instalar](#3-o-que-você-precisa-instalar)
4. [Rodando no seu computador](#4-rodando-no-seu-computador)
5. [Conhecendo a tela de testes (Swagger)](#5-conhecendo-a-tela-de-testes-swagger)
6. [Fazendo login e trocando de perfil](#6-fazendo-login-e-trocando-de-perfil)
7. [Roteiro de testes: visitante (sem login)](#7-roteiro-de-testes-visitante-sem-login)
8. [Roteiro de testes: cliente](#8-roteiro-de-testes-cliente)
9. [Roteiro de testes: administrador](#9-roteiro-de-testes-administrador)
10. [Publicando no Render](#10-publicando-no-render)
11. [Testes automatizados](#11-testes-automatizados)
12. [Problemas comuns](#12-problemas-comuns)
13. [Apresentando o projeto em 5 minutos](#13-apresentando-o-projeto-em-5-minutos)
14. [Referência rápida](#14-referência-rápida)

---

## 1. O que é o projeto

A **E-commerce API** é o "motor" de uma loja virtual: um sistema que recebe pedidos pela internet e responde com dados, sem tela própria. Qualquer front-end (site, aplicativo de celular, painel administrativo) pode se conectar a ela.

Ela resolve as partes centrais de uma loja:

- **Contas de usuário:** cadastro, login e controle de acesso.
- **Catálogo:** produtos com nome, descrição, preço e estoque.
- **Pedidos:** compra de um ou mais produtos, com baixa automática de estoque e acompanhamento do status.

Existem dois perfis:

| Perfil | O que pode fazer |
|---|---|
| **Cliente** | Ver produtos, fazer pedidos, acompanhar e cancelar os próprios pedidos |
| **Administrador** | Tudo do cliente, mais: cadastrar e editar produtos, ajustar estoque, ver todos os pedidos e mudar o status deles |

Quem não está logado (visitante) só consegue ver o catálogo.

---

## 2. Como funciona

### As peças

```
 Navegador / App  ──►  API (FastAPI)  ──►  PostgreSQL  (dados: usuários, produtos, pedidos)
                             │
                             └──────────►  Redis       (controle de tentativas de login)
```

- **FastAPI (Python):** recebe as requisições, valida os dados e aplica as regras de negócio.
- **PostgreSQL:** banco de dados onde tudo fica guardado.
- **Redis:** memória rápida usada para bloquear quem erra a senha muitas vezes seguidas.
- **Docker:** empacota as três peças para rodarem juntas com um único comando.

### Login com tokens (JWT)

1. O usuário envia e-mail e senha.
2. A API devolve um **access token** (vale 30 minutos) e um **refresh token** (vale 7 dias).
3. Em cada requisição protegida, o access token vai no cabeçalho `Authorization: Bearer <token>`.
4. Quando o access token expira, o refresh token gera um novo par sem precisar da senha.

No Swagger tudo isso é automático: você só informa e-mail e senha uma vez (veja a [seção 6](#6-fazendo-login-e-trocando-de-perfil)).

### Regras de um pedido

- O pedido só é criado se **todos** os produtos tiverem estoque suficiente. Se um item falhar, nada é gravado e nenhum estoque é alterado.
- O estoque é baixado no mesmo instante em que o pedido é criado. Mesmo com muitas compras ao mesmo tempo, a API nunca vende mais do que existe.
- Se o mesmo produto aparecer duas vezes no pedido, as quantidades são somadas.
- O nome e o preço do produto são copiados para o pedido. Se o preço mudar depois, o pedido antigo continua com o valor original.
- Valores em dinheiro aparecem como texto com duas casas decimais (ex.: `"59.90"`), para não haver erro de arredondamento.

### Ciclo de vida do pedido

```
pending ──► confirmed ──► shipped ──► delivered
(pendente)  (confirmado)  (enviado)   (entregue)
   │             │
   └─────────────┴──► cancelled (cancelado: o estoque volta)
```

| Quem | Pode fazer |
|---|---|
| Cliente | Cancelar o próprio pedido enquanto ele está `pending` |
| Admin | Avançar o pedido um passo por vez, ou cancelar enquanto está `pending` ou `confirmed` |

Pular etapas (ex.: de `pending` direto para `delivered`) ou mexer em um pedido já entregue/cancelado é recusado.

### Dados de demonstração

Ao iniciar com `SEED_DEMO_DATA=true`, a API cria automaticamente:

| Perfil | E-mail | Senha |
|---|---|---|
| Administrador | `admin@demo.com` | `Admin@1234` |
| Cliente | `cliente@demo.com` | `Cliente@1234` |

E 10 produtos de exemplo. Dois deles servem para testar erros de estoque:

| Produto | Estoque |
|---|---|
| Relógio Digital | 3 (estoque baixo) |
| Óculos de Sol | 0 (esgotado) |

Sempre que a API reinicia, as contas de demonstração voltam à senha padrão e os produtos de exemplo são reativados e reabastecidos. Assim a demo pública se recupera sozinha se alguém bagunçar os dados.

---

## 3. O que você precisa instalar

| Programa | Para quê | Onde baixar |
|---|---|---|
| **Docker Desktop** | Rodar API, banco e Redis | https://www.docker.com/products/docker-desktop |
| **Git** (opcional) | Enviar o código para o GitHub | https://git-scm.com/download/win |

Depois de instalar o Docker Desktop, **abra o programa e espere aparecer "Engine running"** no canto inferior esquerdo. Ele precisa estar aberto sempre que você for rodar o projeto.

---

## 4. Rodando no seu computador

Os comandos abaixo são para o **PowerShell** do Windows (menu Iniciar → digite "PowerShell").

### 4.1 Entrar na pasta do projeto

Extraia o zip e entre na pasta `ecommerce-api` (a que contém o arquivo `docker-compose.yml`):

```powershell
cd "C:\caminho\para\ecommerce-api-v1.2\ecommerce-api"
```

> Dica: no Explorador de Arquivos, abra a pasta, clique na barra de endereço, copie o caminho e cole depois do `cd`, entre aspas.

Para conferir que está no lugar certo:

```powershell
dir docker-compose.yml
```

Deve aparecer o arquivo. Se aparecer erro, você está na pasta errada.

### 4.2 Criar o arquivo de configuração `.env`

Se ainda não existe um `.env` na pasta:

```powershell
copy .env.example .env
```

Agora gere uma chave secreta. Este comando cria uma chave aleatória e já mostra na tela:

```powershell
-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
```

Abra o `.env` no Bloco de Notas:

```powershell
notepad .env
```

Troque a linha `SECRET_KEY=change-me` pela chave gerada, por exemplo `SECRET_KEY=aB3dE9...`. Confira também se existe a linha `SEED_DEMO_DATA=true`. Salve e feche.

> **Vindo da v1.1?** O seu `.env` antigo não tem as linhas de demonstração. Copie para ele o bloco `# --- Demo data ---` do final do `.env.example`.

### 4.3 Subir o projeto

```powershell
docker compose up --build
```

Na primeira vez demora alguns minutos (o Docker baixa as imagens). Está pronto quando aparecer:

```
Demo admin    admin@demo.com: created
Demo customer cliente@demo.com: created
Sample products: 10 created, 0 refreshed
...
Uvicorn running on http://0.0.0.0:8000
```

**Deixe essa janela aberta**: ela mostra os registros (logs) da API enquanto você testa.

### 4.4 Abrir no navegador

| Endereço | O que é |
|---|---|
| http://localhost:8000 | Página inicial, com o status da API |
| http://localhost:8000/docs | **Swagger**: tela para testar todos os endpoints |
| http://localhost:8000/redoc | Documentação em formato de leitura |
| http://localhost:8000/health | Verificação de saúde (banco e Redis) |

![Página inicial](images/01-pagina-inicial.png)

### 4.5 Parar, reiniciar e começar do zero

| Ação | Comando |
|---|---|
| Parar | `Ctrl + C` na janela do Docker, ou `docker compose down` em outra janela |
| Subir de novo (sem rebuild) | `docker compose up` |
| Subir em segundo plano | `docker compose up -d` (para ver os logs: `docker compose logs -f api`) |
| Apagar o banco e começar do zero | `docker compose down -v` e depois `docker compose up --build` |
| Recriar os dados de demonstração | `docker compose exec api python -m app.scripts.seed` |
| Criar um admin com seu e-mail | `docker compose exec api python -m app.scripts.create_admin --email voce@email.com --name "Seu Nome"` |

---

## 5. Conhecendo a tela de testes (Swagger)

Abra http://localhost:8000/docs.

![Swagger](images/02-swagger.png)

- No topo ficam as **contas de demonstração** e o botão **Authorize**.
- Os endpoints estão agrupados: **auth** (contas), **products** (produtos), **orders** (pedidos) e **system**.
- O **cadeado** ao lado de um endpoint indica que ele exige login.
- Cores: verde `POST` cria, azul `GET` consulta, laranja `PATCH` altera.

**Como executar qualquer endpoint:**

1. Clique na linha do endpoint para abrir.
2. Clique em **Try it out**.
3. Preencha os campos ou o corpo (Request body).
4. Clique em **Execute**.
5. Role até **Server response**: veja o **Code** (ex.: 200, 201, 422) e o **Response body**.

### Como pegar o ID de um produto ou pedido

Vários endpoints pedem um `product_id` ou `order_id`. Para pegar um:

1. Execute `GET /products` (ou `GET /orders`).
2. No Response body, copie o valor de `"id"` (algo como `0698a672-bf4c-4642-983d-56e814a73f91`), **sem as aspas**.

---

## 6. Fazendo login e trocando de perfil

1. Clique no botão **Authorize** (no topo, à direita).
2. Preencha:
   - **username:** o e-mail (ex.: `cliente@demo.com`)
   - **password:** a senha (ex.: `Cliente@1234`)
   - Deixe `client_id` e `client_secret` **em branco**.
3. Clique em **Authorize** e depois em **Close**.

![Login pelo Authorize](images/03-authorize.png)

Os cadeados ficam fechados: a partir daí, todas as requisições vão com o seu token. O login continua ativo mesmo se você recarregar a página.

**Para trocar de perfil** (ex.: de cliente para admin): clique em **Authorize → Logout**, e faça login de novo com a outra conta.

> Errou a senha 5 vezes em 1 minuto? A API responde **429 (Too many requests)**. Espere 1 minuto e tente de novo.

---

## 7. Roteiro de testes: visitante (sem login)

Se estiver logado, faça **Logout** antes.

| # | Teste | Endpoint | O que preencher | Resultado esperado |
|---|---|---|---|---|
| 1 | Ver o catálogo | `GET /products` | nada | **200**, lista com 10 produtos (`total: 10`) |
| 2 | Buscar por nome | `GET /products` | `search`: `camiseta` | **200**, só a "Camiseta Básica Preta" |
| 3 | Ordenar por preço | `GET /products` | `sort`: `-price` | **200**, do mais caro para o mais barato |
| 4 | Paginação | `GET /products` | `page`: `2`, `page_size`: `3` | **200**, 3 itens, `pages: 4` |
| 5 | Ver um produto | `GET /products/{product_id}` | um `id` copiado do teste 1 | **200** com os dados do produto |
| 6 | ID inválido | `GET /products/{product_id}` | `abc` | **422** (formato inválido) |
| 7 | Tentar criar produto | `POST /products` | qualquer coisa | **401** (precisa de login) |
| 8 | Tentar ver pedidos | `GET /orders` | nada | **401** |

---

## 8. Roteiro de testes: cliente

Faça login com `cliente@demo.com` / `Cliente@1234`.

### 8.1 Conta

| # | Teste | Endpoint | Resultado esperado |
|---|---|---|---|
| 1 | Ver meus dados | `GET /auth/me` | **200**, `"is_admin": false` |

**Criar uma conta nova (opcional):** use `POST /auth/register` com:

```json
{
  "email": "seu.nome@example.com",
  "password": "MinhaSenha1",
  "full_name": "Seu Nome"
}
```

Resultado: **201**. A senha precisa ter de 8 a 72 caracteres, com letras e pelo menos um número ou símbolo. Teste também uma senha fraca, como `"12345678"`: o resultado é **422**. Cadastrar o mesmo e-mail de novo dá **409**.

### 8.2 Fazer um pedido

1. Execute `GET /products` e copie o `id` de dois produtos (ex.: "Caneca de Cerâmica" e "Boné Aba Curva"). Anote o `stock` de cada um.
2. Abra `POST /orders` → **Try it out** e cole no Request body (trocando pelos seus IDs):

```json
{
  "items": [
    { "product_id": "COLE-O-ID-DA-CANECA-AQUI", "quantity": 2 },
    { "product_id": "COLE-O-ID-DO-BONE-AQUI", "quantity": 1 }
  ]
}
```

3. **Execute.** Resultado esperado: **201**, com `"status": "pending"`, o `subtotal` de cada item e o `total` do pedido. **Copie o `id` do pedido.**

![Criando um pedido](images/04-criar-pedido.png)

4. Execute `GET /products/{product_id}` da caneca: o `stock` diminuiu 2.

### 8.3 Acompanhar pedidos

| # | Teste | Endpoint | Resultado esperado |
|---|---|---|---|
| 1 | Listar meus pedidos | `GET /orders` | **200**, o pedido criado aparece |
| 2 | Filtrar por status | `GET /orders` com `status`: `pending` | **200**, só os pendentes |
| 3 | Ver um pedido | `GET /orders/{order_id}` | **200** com os itens |

### 8.4 Cancelar um pedido

1. `POST /orders/{order_id}/cancel` com o id do pedido → **200**, `"status": "cancelled"`.
2. Confira em `GET /products/{product_id}`: o estoque voltou ao valor original.
3. Tente cancelar de novo → **422** (já está cancelado).

### 8.5 Testando as regras (erros esperados)

| # | Teste | Request body | Resultado esperado |
|---|---|---|---|
| 1 | Produto esgotado | "Óculos de Sol" com `quantity: 1` | **422**, `Insufficient stock` |
| 2 | Mais do que o estoque | "Relógio Digital" com `quantity: 5` (só há 3) | **422** e nada é gravado |
| 3 | Mesmo produto repetido | "Relógio Digital" duas vezes, `quantity: 2` em cada (soma 4) | **422**, as quantidades são somadas |
| 4 | Quantidade negativa | `quantity: -1` | **422** |
| 5 | Pedido vazio | `{"items": []}` | **422** |
| 6 | Produto inexistente | `product_id`: `00000000-0000-0000-0000-000000000000` | **404** |
| 7 | Pedido misto | um item com estoque e outro esgotado | **422** e o estoque do item válido **não** muda |

### 8.6 O que o cliente não pode fazer

| # | Teste | Endpoint | Resultado esperado |
|---|---|---|---|
| 1 | Criar produto | `POST /products` | **403** (Admin privileges required) |
| 2 | Alterar estoque | `PATCH /products/{id}/stock` | **403** |
| 3 | Mudar status de pedido | `PATCH /orders/{id}/status` | **403** |
| 4 | Ver pedido de outra pessoa | `GET /orders/{id}` com o id de um pedido de outra conta | **404** |

> Para o teste 4: crie um pedido com uma segunda conta de cliente (8.1), copie o id, volte para `cliente@demo.com` e tente abrir.

---

## 9. Roteiro de testes: administrador

Faça **Logout** e login com `admin@demo.com` / `Admin@1234`. Confira em `GET /auth/me`: `"is_admin": true`.

### 9.1 Cadastrar um produto

`POST /products` com:

```json
{
  "name": "Jaqueta Corta-Vento",
  "description": "Leve e impermeável",
  "price": "219.90",
  "stock": 12
}
```

Resultado: **201**. Copie o `id`.

Validações para testar (todas devem dar **422**):

| Body | Motivo |
|---|---|
| `"price": "0"` | Preço precisa ser maior que zero |
| `"price": "10.999"` | No máximo 2 casas decimais |
| `"stock": -5` | Estoque não pode ser negativo |
| `"name": ""` | Nome obrigatório |

### 9.2 Editar um produto

`PATCH /products/{product_id}` enviando só o que mudou:

```json
{ "price": "199.90" }
```

Resultado: **200** com o novo preço.

### 9.3 Ajustar o estoque

`PATCH /products/{product_id}/stock`:

| Body | Efeito | Resultado esperado |
|---|---|---|
| `{"quantity": 10}` | Entrada de 10 unidades | **200**, estoque +10 |
| `{"quantity": -3}` | Saída de 3 unidades | **200**, estoque -3 |
| `{"quantity": -1000}` | Retirar mais do que existe | **422**, estoque não muda |

### 9.4 Desativar e reativar um produto

1. `PATCH /products/{product_id}` com `{"is_active": false}` → **200**.
2. `GET /products` → o produto sumiu do catálogo. `GET /products/{product_id}` → **404**.
3. Reative com `{"is_active": true}`.

Produtos desativados também não podem ser comprados (**404** ao criar pedido).

### 9.5 Gerenciar pedidos

1. Faça um pedido como cliente (seção 8.2) ou crie um aqui mesmo como admin.
2. `GET /orders` → como admin, você vê **os pedidos de todos os usuários**.
3. Pegue o `id` de um pedido `pending` e use `PATCH /orders/{order_id}/status`, um passo de cada vez:

| Passo | Body | Resultado |
|---|---|---|
| 1 | `{"status": "confirmed"}` | **200** |
| 2 | `{"status": "shipped"}` | **200** |
| 3 | `{"status": "delivered"}` | **200** |
| 4 | `{"status": "cancelled"}` | **422**: pedido entregue não pode ser cancelado |

Mais testes de fluxo:

| Teste | Resultado esperado |
|---|---|
| Em um pedido `pending`, enviar `{"status": "delivered"}` | **422** (não pode pular etapas) |
| Em um pedido `confirmed`, enviar `{"status": "cancelled"}` | **200** e o estoque volta |
| Como cliente, tentar cancelar um pedido `confirmed` em `POST /orders/{id}/cancel` | **422** (só o admin pode, nessa fase) |

### 9.6 Verificar a saúde do sistema

`GET /health` → **200** com:

```json
{ "status": "ok", "version": "1.2.0", "checks": { "database": "ok", "redis": "ok" } }
```

Se o banco estiver fora do ar, a resposta é **503**.

---

## 10. Publicando no Render

O arquivo `render.yaml` descreve tudo que o Render precisa criar: a API (via Docker), o banco PostgreSQL e o Redis (que no Render se chama **Key Value**). Tudo no plano gratuito.

### 10.1 Enviar o código para o GitHub

Na pasta do projeto, no PowerShell:

```powershell
git status
```

Se aparecer `fatal: not a git repository`, a pasta não está ligada ao seu repositório. Nesse caso, copie o conteúdo da v1.2 para dentro da pasta do seu repositório (sem apagar a pasta oculta `.git` dele, e sem copiar o `.env`).

Depois:

```powershell
git add .
git commit -m "feat: demo data, Swagger login and Render blueprint"
git push
```

> O `.env` **não** vai para o GitHub (está no `.gitignore`). Isso é proposital: ele contém sua chave secreta.

### 10.2 Criar os serviços pelo Blueprint

1. Entre em https://dashboard.render.com.
2. Clique em **New +** → **Blueprint**.
3. Conecte sua conta do GitHub (se pedir) e escolha o repositório `ecommerce-api`.
4. O Render lê o `render.yaml` e mostra 3 recursos: `ecommerce-api`, `ecommerce-db` e `ecommerce-redis`. Clique em **Apply** / **Deploy Blueprint**.
5. Aguarde o build (alguns minutos). Acompanhe em **ecommerce-api → Logs**. Está pronto quando aparecer `Uvicorn running`.
6. Abra a URL do serviço (algo como `https://ecommerce-api-xxxx.onrender.com`) e acrescente `/docs`.

Você não precisa configurar nada à mão:

- `DATABASE_URL` e `REDIS_URL` são preenchidas pelo Render.
- `SECRET_KEY` é gerada automaticamente.
- As migrações rodam e os dados de demonstração são criados a cada deploy.

### 10.3 Se você já tem o serviço antigo no Render

O serviço antigo (v1.0) usa um banco com estrutura diferente. O caminho mais simples:

1. Crie os serviços novos pelo Blueprint (10.2).
2. Teste a nova URL.
3. Apague o serviço e o banco antigos em **Settings → Delete**.
4. Atualize o link da demo no `README.md` e no `README.en.md` com a nova URL, e faça commit/push.

### 10.4 Limitações do plano gratuito

- O serviço "dorme" após cerca de 15 minutos sem uso. A primeira requisição depois disso pode demorar perto de 1 minuto. Antes de mandar o link para um recrutador, abra a página uma vez para "acordar" a API.
- O PostgreSQL gratuito do Render tem prazo de validade e precisa ser recriado depois de um tempo. Confira as regras atuais em https://render.com/docs/free. Como os dados de demonstração são recriados a cada inicialização, basta recriar o banco e fazer um novo deploy.
- O Redis gratuito não guarda dados em disco. Para esta API isso não importa: ele só conta tentativas de login.

### 10.5 Mudar as senhas da demo

No Render, abra **ecommerce-api → Environment** e altere `DEMO_ADMIN_PASSWORD` e `DEMO_CUSTOMER_PASSWORD`. Salve: o serviço reinicia com as novas senhas. Lembre de atualizar o README.

> Para desligar os dados de demonstração em um ambiente real, defina `SEED_DEMO_DATA=false`.

---

## 11. Testes automatizados

O projeto tem 34 testes que verificam login, permissões, regras de estoque, fluxo de pedidos e dados de demonstração. Eles rodam sozinhos no GitHub a cada push (aba **Actions** do repositório).

Para rodar no seu computador com o Docker já de pé:

```powershell
docker compose exec api sh -c "pip install -q -r requirements-dev.txt && python -m pytest -q"
```

Os testes usam um banco SQLite temporário e não mexem nos seus dados.

Resultado esperado: `34 passed`.

---

## 12. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `error during connect` / `Docker daemon is not running` | Docker Desktop fechado | Abra o Docker Desktop e espere "Engine running" |
| `port is already allocated` (8000, 5432 ou 6379) | Outro programa usando a porta | Feche o outro programa ou outro projeto Docker (`docker ps` mostra o que está rodando) |
| `SECRET_KEY ... at least 32 characters` ou `placeholder value` | Chave ausente, curta ou igual ao exemplo | Gere uma chave nova (4.2) |
| `./docker-entrypoint.sh: not found` ou `exec format error` | O arquivo foi salvo com quebras de linha do Windows | No VS Code, abra o arquivo, clique em `CRLF` no canto inferior direito, escolha `LF`, salve e rode `docker compose up --build` |
| Login de demo não funciona localmente | `SEED_DEMO_DATA` não está no `.env` | Adicione as linhas de demo (4.2) ou rode `docker compose exec api python -m app.scripts.seed` |
| **401** em tudo, mesmo logado | Token expirou (30 min) | Authorize → Logout → login de novo |
| **429** no login | Muitas tentativas erradas | Espere 1 minuto |
| Demo do Render demora a abrir | Serviço gratuito "dormindo" | Aguarde até 1 minuto |
| Erro de banco após atualizar da v1.0 | Estrutura antiga do banco | `docker compose down -v` e `docker compose up --build` |

---

## 13. Apresentando o projeto em 5 minutos

Roteiro sugerido para uma entrevista ou um vídeo curto:

1. **Página inicial** (`/`): mostre o status "All systems operational" e a visão geral dos endpoints.
2. **Swagger** (`/docs`): login como cliente pelo **Authorize**.
3. **Pedido com sucesso:** compre 2 unidades de um produto e mostre o estoque baixando.
4. **Regra de negócio:** tente comprar o "Óculos de Sol" (esgotado) e mostre o **422**.
5. **Segurança:** como cliente, tente criar um produto e mostre o **403**.
6. **Admin:** troque para o admin, avance o pedido `confirmed → shipped → delivered` e mostre que pular etapas é recusado.
7. **Código:** mostre a separação em módulos (`app/services/...`), a transação com bloqueio de linha em `orders/service.py` e os testes em `tests/`.

Pontos técnicos que valem mencionar: transação atômica com `SELECT ... FOR UPDATE`, `Decimal` para dinheiro, tokens com tipo validado, limite de tentativas no Redis, migrações com Alembic, CI com testes, deploy com Docker.

---

## 14. Referência rápida

### Endpoints

| Método | Rota | Acesso | Para quê |
|---|---|---|---|
| POST | `/auth/register` | Público | Criar conta de cliente |
| POST | `/auth/login` | Público | Login (JSON) |
| POST | `/auth/token` | Público | Login por formulário (botão Authorize) |
| POST | `/auth/refresh` | Público | Renovar tokens |
| GET | `/auth/me` | Logado | Meus dados |
| GET | `/products` | Público | Listar/buscar produtos |
| GET | `/products/{id}` | Público | Ver produto |
| POST | `/products` | Admin | Criar produto |
| PATCH | `/products/{id}` | Admin | Editar / desativar produto |
| PATCH | `/products/{id}/stock` | Admin | Entrada/saída de estoque |
| POST | `/orders` | Logado | Fazer pedido |
| GET | `/orders` | Logado | Listar pedidos (admin vê todos) |
| GET | `/orders/{id}` | Logado | Ver pedido |
| POST | `/orders/{id}/cancel` | Dono | Cancelar pedido pendente |
| PATCH | `/orders/{id}/status` | Admin | Mudar status |
| GET | `/health` | Público | Saúde do sistema |

### Códigos de resposta

| Código | Significado |
|---|---|
| **200** | Deu certo |
| **201** | Criado com sucesso |
| **401** | Não está logado ou o token expirou |
| **403** | Logado, mas sem permissão (ex.: cliente em rota de admin) |
| **404** | Não encontrado |
| **409** | Conflito (e-mail já cadastrado) |
| **422** | Dados inválidos ou regra de negócio violada |
| **429** | Muitas tentativas de login |
| **500** | Erro inesperado no servidor |
| **503** | Banco de dados fora do ar (no `/health`) |
