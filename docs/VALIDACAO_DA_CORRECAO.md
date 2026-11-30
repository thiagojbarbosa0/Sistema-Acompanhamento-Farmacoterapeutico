# Registro técnico de correção e validação (18/11/2026)

> Registro da revisão anterior. Para a modelagem atual e a migração de consultas, consulte o [guia do backend](../backend/README.md).

## 1. Falha de inicialização corrigida

No arquivo `backend/app/db.py`, `initialize()` enviava `CREATE FUNCTION ... RAISE EXCEPTION 'Profissional % inexistente'` usando `conn.exec_driver_sql(executable)`. O driver psycopg (paramstyle `pyformat`) interpretava o caractere `%` e interrompia o `lifespan` da aplicação com `incomplete placeholder: '%'`. A execução mudou para `conn.execute(text(executable))`, de forma que o compilador SQLAlchemy gere `%%` para o driver, mantendo o SQL PL/pgSQL original.

Um teste automatizado (`backend/tests/test_db_postgres_sql.py`) verifica a geração do `%%` na compilação. Os gatilhos, os dados e o modelo de 20 tabelas não foram alterados.

## 2. Ajuste de dependências

O requisito `psycopg[binary]==3.2.7` foi trocado por `psycopg[binary]>=3.2.10,<3.4`, por indisponibilidade do wheel 3.2.7 no Fedora do usuário. O ambiente Docker continua usando Python 3.12 e versões fixas de FastAPI, Uvicorn e SQLAlchemy, preservando a arquitetura. Para testes SQLite locais, adicionou-se `backend/requirements-dev-local.txt`, sem necessidade de driver PostgreSQL no host.

## 3. Saúde e diagnóstico

- `GET /health` retorna JSON com `status` e `database`, e depende de FastAPI e PostgreSQL.
- `frontend/index.html` inclui atalho `/health` e indicador de estado.
- `scripts/DIAGNOSTICAR_HEALTH_FEDORA.sh` consulta a porta, o endpoint dentro do contêiner, o proxy e logs sem iniciar/parar contêineres.
- `scripts/EXECUTAR_E_VALIDAR_FEDORA.sh` inicia banco → backend → Nginx, confirma healthchecks, registra logs e executa dados fictícios/consultas/testes; em caso de falha, apresenta o diagnóstico.

## 4. Artefatos e fontes

O ZIP original não continha os dois XMLs de diagramas, apesar de referenciá-los no manifesto. Como recuperação **documentada, não como restauração dos originais**, foram criados XMLs draw.io editáveis a partir dos relatórios, slides e do esquema SQLAlchemy. Para detalhes e ressalvas, veja `docs/ORIGEM_DOS_DIAGRAMAS_RECONSTRUIDOS.md`. Os PDFs dos relatórios e da apresentação não foram editados.

## 5. Validações executadas fora do Fedora

- **16 de 16 testes Python** passaram usando SQLite auxiliar.
- Validador da entrega passou com 20 tabelas, 29 restrições de FK, 31 conexões FK e 2 diagramas editáveis.
- Sintaxe Bash, JavaScript e Python conferida.
- **Não foi possível iniciar o PostgreSQL real/Docker neste ambiente de geração**. É obrigatório reproduzir no Fedora o teste de saúde, a carga de dados, as triggers e as oito consultas SQL antes da entrega definitiva.

## 6. Comandos sugeridos no Fedora

```bash
bash scripts/PREPARAR_FEDORA.sh
bash scripts/EXECUTAR_E_VALIDAR_FEDORA.sh
# Alternativa, somente diagnóstico:
bash scripts/DIAGNOSTICAR_HEALTH_FEDORA.sh
```

Somente dados fictícios devem ser utilizados. Aplicação acadêmica sem autenticação, inadequada para registros reais de pacientes.
