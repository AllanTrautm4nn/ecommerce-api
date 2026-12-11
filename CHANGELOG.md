# Changelog

## [1.2.0] - 2026-12-10

### Novidades
- Dados de demonstração (`app/scripts/seed.py`): conta admin, conta cliente e 10 produtos de exemplo, criados ao iniciar com `SEED_DEMO_DATA=true`. Pode rodar várias vezes sem duplicar nada.
- Login direto pelo botão **Authorize** do Swagger (`POST /auth/token`, OAuth2 password flow). O login continua ativo ao recarregar a página.
- Contas de demonstração exibidas no topo do Swagger quando a demo está ligada.
- Deploy no Render com um clique via `render.yaml` (API + PostgreSQL + Key Value).
- `DATABASE_URL` no formato `postgres://` / `postgresql://` é convertida automaticamente para `asyncpg`.
- A API usa a porta definida em `PORT` (exigência do Render), com padrão 8000.
- Manual completo em `docs/MANUAL.md` e capturas de tela no README.

## [1.1.0] - 2026-12-10

### Segurança
- Rotas de escrita de produtos e de alteração de status de pedidos agora exigem administrador (antes eram abertas a qualquer pessoa / qualquer usuário logado).
- O refresh token não é mais aceito como access token, e vice-versa.
- Token de usuário removido ou inativo passa a ser rejeitado.
- `python-jose` e `passlib` (sem manutenção, incompatíveis com bcrypt 5) substituídos por `PyJWT` e `bcrypt`.
- `SECRET_KEY` validada (mínimo de 32 caracteres, recusa valor de exemplo).
- Limite de tentativas de login via Redis e proteção contra enumeração de e-mails por tempo de resposta.
- Senha com regras mínimas; e-mail normalizado para minúsculas.
- Erros internos não expõem mais detalhes ao cliente; SQL não é mais exibido no log por padrão.
- Container roda com usuário sem privilégios; banco e Redis não são expostos em produção.

### Correções
- Quantidade negativa ou zero em pedido aumentava o estoque: agora é rejeitada.
- Venda acima do estoque com pedidos simultâneos: produtos são bloqueados (`FOR UPDATE`).
- Produtos repetidos no mesmo pedido são somados antes de checar o estoque.
- Produtos inativos não podem mais ser comprados.
- ID inválido em `/products/{id}` gerava erro 500: agora retorna 422.
- Ajuste de estoque negativo deixava o valor inconsistente na sessão: agora é uma atualização atômica.
- Busca de produtos trata `%` e `_` literalmente.
- `PATCH /products/{id}` não permite apagar nome/preço com `null`.
- Valores monetários migrados de `float` para `Decimal`/`NUMERIC(12,2)`.
- `requirements.txt` estava em UTF-16 (falhava no `pip install` em Linux/Docker).

### Novidades
- `GET /auth/me`, `GET /orders` (paginado, filtro por status) e `POST /orders/{id}/cancel`.
- Fluxo de status validado, com devolução ao estoque no cancelamento.
- Ordenação e total de páginas na listagem de produtos.
- Script `app.scripts.create_admin`.
- Página inicial com status da API; `/health` verifica banco e Redis.
- Migrações com Alembic, aplicadas automaticamente no Docker.
- Testes automatizados (31) e CI com lint + testes.

### Estrutura
- Código movido para o pacote `app/`, com camada `service` separada das rotas.
- Chaves estrangeiras, constraints de preço/estoque/quantidade e índices.
- `docker-compose.override.yml` para desenvolvimento; `requirements-dev.txt` separado.
- Documentação em português e inglês.
