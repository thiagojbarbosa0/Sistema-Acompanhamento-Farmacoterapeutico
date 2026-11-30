# Backend — Etapa 3

Stack: **Python 3.12 + FastAPI + SQLAlchemy + PostgreSQL 16**. O banco oficial é PostgreSQL. O SQLite só é usado pelo pytest com base temporária.

- `app/schema.py`: definição das 20 relações, PKs/FKs/UNIQUE/CHECK.
- `app/db.py`: conexão e aplicação das triggers na inicialização.
- `app/main.py`: CRUD genérico, prontuário, metadados e relatórios.
- `app/seed_demo.py`: exemplos inteiramente fictícios.
- `app/check_postgres.py`: teste transacional das regras do PostgreSQL.
- `sql/01_schema_postgres.sql`: DDL do esquema físico.
- `sql/02_integrity.sql`: triggers de integridade de conselho e subclasses profissionais.
- `sql/04_desvincular_consulta_atendimento.sql`: migração do vínculo opcional legado.
- `sql/03_consultas_academicas.sql`: 8 consultas com JOIN, agrupamento e filtros.
- `examples/requisicoes.http`: exemplos para REST Client e Swagger.
- `tests/`: testes automatizados com SQLite auxiliar.

Execute pela raiz com `docker compose up --build -d`. Abra `/docs` ou `/api/meta` pela porta local do frontend. O backend não é exposto diretamente na máquina por padrão.

## Atualizar uma base PostgreSQL legada

1. Faça um backup do banco e pare as instâncias da versão antiga do backend.
2. Suba o backend reconstruído com `docker compose up -d --build --wait`. A inicialização aplica a migração em uma transação e espera a liberação do bloqueio de migração se outra instância estiver inicializando.
3. Confira `/health` e execute `docker compose exec -T backend python -m app.check_postgres`. Para verificar a migração e a repetição em um schema temporário, execute, em Bash, `docker compose exec -T backend python - < backend/tests/postgres_migration.py`.

A migração remove a coluna `atendimento.id_consulta`, sua FK e os gatilhos correspondentes.
As consultas, os atendimentos e suas referências ao paciente são preservados. Para voltar à
versão anterior com as referências históricas, restaure o backup. Antes de retomar a operação,
atualize os clientes que enviavam `id_consulta` ao cadastrar ou editar atendimentos.
