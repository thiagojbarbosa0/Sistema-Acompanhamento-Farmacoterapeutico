# Roteiro de demonstração — versão final

**Duração sugerida: 12–15 minutos.** O foco é demonstrar a ligação entre regra de negócio, modelo e implementação, sem transformar a apresentação em uma leitura de código.

## Antes de começar

Na raiz do projeto:

```bash
bash scripts/SUPER_MEGA_FEDORA.sh preparar
bash scripts/SUPER_MEGA_FEDORA.sh apresentar
```

A aplicação fica em `http://127.0.0.1:8080`, o Swagger em `/docs` e o healthcheck em `/health`. Se a porta tiver sido alterada no `.env`, use o valor de `APP_PORT`.

## Sequência sugerida

| Tempo | O que mostrar | O que explicar |
|---|---|---|
| 0–1 min | Problema e objetivo | O sistema organiza pacientes, profissionais, consultas, atendimentos e histórico farmacoterapêutico. |
| 1–4 min | EER no diagrams.net | Entidades, relacionamentos, atributos, contato de emergência como entidade fraca e especialização profissional. Ressalte que o XML desta revisão foi reconstruído e deve ser conferido com o minimundo. |
| 4–6 min | Modelo relacional | As 20 relações, PKs/FKs, PK=FK em contato, chaves compostas e tabelas associativas. |
| 6–8 min | PostgreSQL no terminal | Mostre `\dt`, `\d atendimento` e `\d medicao_clinica`; explique o CHECK de executor e as duas FKs compostas da medição. |
| 8–11 min | Interface | Abra o painel, selecione o paciente fictício `00000000001` e mostre o prontuário, o histórico de consultas e os relatórios. |
| 11–13 min | Consultas SQL | Execute Q5 para explicar `LEFT JOIN` + `COUNT` ou Q7 para explicar os vínculos de estagiário e supervisor. |
| 13–15 min | Testes e encerramento | Mostre healthcheck, teste de integridade PostgreSQL e ressalvas de segurança/diagramas. |

## Comandos para a demonstração

Verificar os serviços:

```bash
docker compose ps
curl -fsS http://127.0.0.1:8080/health
```

Entrar no PostgreSQL:

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Dentro do `psql`:

```sql
\dt
\d atendimento
\d medicao_clinica
SELECT cpf, nome_completo FROM paciente ORDER BY nome_completo;
\q
```

Executar as oito consultas:

```bash
docker compose exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < backend/sql/03_consultas_academicas.sql
```

Executar os testes de integridade específicos do PostgreSQL:

```bash
docker compose exec -T backend python -m app.check_postgres
```

## Perguntas que o grupo deve conseguir responder

- Por que CPF foi escolhido como chave primária das entidades de pessoas?
- Por que `CONTATO_EMERGENCIA` usa o CPF do paciente simultaneamente como PK e FK?
- Como a PK de `PACIENTE_CONDICAO` permite episódios recorrentes?
- Como a especialização distingue médico, farmacêutico e enfermeiro?
- Como o banco garante que um atendimento seja direto ou supervisionado?
- Por que a medição utiliza duas FKs compostas?
- Qual regra do EER não está integralmente imposta pelo banco? A participação mínima de um parâmetro por agendamento.
- Por que consultas e atendimentos são independentes?

## Cuidados

- Use somente dados fictícios.
- Não mostre o conteúdo do `.env` nem a senha do banco.
- Não use `docker compose down -v`: isso apagaria o volume do PostgreSQL.
- Não afirme que o sistema está pronto para uso clínico real.
- Não apresente os diagramas reconstruídos como se fossem os arquivos originais do grupo.
