# Cartão de bolso — Acompanhamento Farmacoterapêutico

**Sistema:** EER Chen → mapeamento relacional → PostgreSQL 16/FastAPI → frontend/Nginx. 20 tabelas, 28 restrições de FK, oito consultas SQL. A validação inclui pytest, integridade e migração do PostgreSQL e teste do prontuário no navegador.

**Três decisões para defender:** CPF é PK de paciente/profissional/estagiário; contato tem PK=FK (0..1 por paciente); paciente_condicao tem PK (CPF, condição, data_inicio) para recorrências.

**Integridade:** CHECK do atendimento = profissional sozinho OU estagiário+supervisor. Gatilhos de conselho e subclasses. Consultas e atendimentos têm referência própria ao paciente. Medição agendada usa FKs compostas para CPF e parâmetro previstos. Participação mínima de um parâmetro por agendamento está no EER, mas não é plenamente imposta pelo banco.

**SQL:** JOIN só correspondências; LEFT JOIN mantém sem correspondência; COUNT(coluna da direita) retorna 0 nos sem vínculo; HAVING filtra grupos; NULL usa IS NULL; Q8 conta episódios de uso, não medicamentos distintos.

**Em casa:** `bash scripts/SUPER_MEGA_FEDORA.sh preparar`

**Na apresentação:** `bash scripts/SUPER_MEGA_FEDORA.sh apresentar`

**Banco:** `docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'`

**SQL Q1–Q8:** `docker compose exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < backend/sql/03_consultas_academicas.sql`

**Conferir:** `docker compose ps -a`; `curl -i http://127.0.0.1:8080/health`

**Parar sem apagar:** `docker compose down` (não `down -v`).

**Não prometer:** XMLs reconstruídos não são os originais; testes SQLite não comprovam triggers; sem autenticação, sistema não é para pacientes reais.
