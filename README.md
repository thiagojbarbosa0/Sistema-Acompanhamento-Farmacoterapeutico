# Sistema de Acompanhamento Farmacoterapêutico — Grupo 3

**Entrega final cumulativa — Etapas 1, 2, 3 e 4**  
UFPE · Projeto de Banco de Dados · 2026

O projeto reúne cadastro de pacientes, profissionais, consultas, atendimentos, agendamento de medições, parâmetros clínicos, medicamentos, condições de saúde, reações e exames.

## Material de estudo e apresentação (versão ampliada)

- **Guia técnico atualizado:** [Guia de estudos em Markdown](estudo/GUIA_COMPLETO_DE_ESTUDOS.md), com EER/Chen, 20 tabelas, 28 restrições de FK, Q1–Q8, arquitetura e exercícios com gabarito. As versões PDF e DOCX registram a entrega anterior.
- **Revisão rápida:** `estudo/CARTAO_DE_BOLSO.md`.
- **Revisão técnica e pendências:** `docs/REVISAO_FINAL_E_PENDENCIAS.md`.
- **Roteiro de demonstração:** `docs/ROTEIRO_DE_DEMONSTRACAO_FINAL.md`.
- **Checklist de entrega:** `docs/CHECKLIST_ENTREGA_FINAL.md`.
- **Conferência operacional:** `estudo/CHECKLIST_APRESENTACAO.md`.
- **Demonstração:** `docs/ROTEIRO_APRESENTACAO.md` e `docs/EXECUCAO_E_DEMONSTRACAO.md`.
- **Falas para oito integrantes:** `docs/ROTEIRO_8_PESSOAS.md`.
- **Consultas no terminal sem escrita no banco:** `bash scripts/CONSULTAS_TERMINAL_FEDORA.sh`.

**Importante:** os XMLs draw.io nesta revisão permanecem **reconstruções**, não os diagramas originais; confirmar com os desenhos autênticos se disponíveis. Os relatórios e slides da entrega original podem descrever o modelo anterior. Consulte os XMLs, o dicionário e o esquema para a revisão atual.

## Onde estão os entregáveis

| Etapa | Entrega |
|---|---|
| 1 — EER | `diagramas/EER_FINAL.drawio.xml` + `relatorios/ETAPA_1_MODELO_EER_FINAL.pdf` |
| 2 — Relacional | `diagramas/RELACIONAL_FINAL.drawio.xml` + `relatorios/ETAPA_2_MAPEAMENTO_RELACIONAL_FINAL.pdf` |
| 3 — Backend + banco | `backend/` (FastAPI, SQLAlchemy, SQL, testes, requisições HTTP), `docker-compose.yml` |
| 4 — Frontend + consultas | `frontend/` (HTML/CSS/JS), `backend/sql/03_consultas_academicas.sql`, o mesmo Compose |

Os XMLs são editáveis no **https://app.diagrams.net/**, sem conversão de notação. **ATENÇÃO: os dois XMLs não estavam presentes no ZIP recebido; foram reconstruídos a partir dos relatórios EER/relacional e do esquema do banco (não são os desenhos originais do grupo).** O EER reconstruído usa as formas de Chen: retângulos (entidades), losangos (relacionamentos), elipses (atributos) e sublinhado de chaves. Revisar visualmente ambos os XMLs no diagrams.net antes do envio; compartilhar com o e-mail do professor se exigido no enunciado.

## Regra final das chaves

- `PACIENTE`, `PROFISSIONAL_SAUDE` e `ESTAGIARIO`: **CPF** como PK única (`CHAR(11)` lógico / `VARCHAR(11)` no banco), sem `id_paciente`, `id_profissional` ou `id_estagiario`.
- Tabelas que referenciam essas pessoas usam `cpf_paciente`, `cpf_profissional` e `cpf_estagiario`, conforme papel.
- `CONTATO_EMERGENCIA`: entidade fraca de `PACIENTE` no EER; `cpf_paciente` é **PK e FK** e permite no máximo um contato por paciente.
- `MEDICO`, `FARMACEUTICO` e `ENFERMEIRO`: `cpf_profissional` é **PK e FK** da superclasse.
- `AGENDAMENTO_PARAMETRO` e `PACIENTE_CONDICAO`: PKs compostas, sem ID artificial.
- Consultas e atendimentos são eventos independentes, com vínculo próprio ao paciente pelo CPF. O prontuário permite acessar as consultas por paciente, em ordem da mais recente para a mais antiga.
- `id_consulta`, `id_medicao`, `id_uso` e demais IDs de eventos/catálogos foram mantidos para identificar ocorrências distintas.

## Inicialização rápida no Fedora (um único script)

Se o pacote já foi extraído, entre em `Grupo3_Farmacoterapia_Completo` e execute:

```bash
bash scripts/SUPER_MEGA_FEDORA.sh tudo
```

Esse script prepara o ambiente e as imagens, inicia banco/API/frontend em ordem, valida a integridade e as consultas SQL, coleta evidências e tenta abrir a interface e o Swagger. Ele reutiliza o `.env` existente e **não apaga o volume PostgreSQL**. Modos separados: `preparar`, `apresentar`, `diagnosticar`.

**Nota para a entrega:** os dois diagramas editáveis são reconstruções, não os arquivos originais do grupo; revise a fidelidade visual e a notação no diagrams.net antes de entregar ao professor.

## Executar com Docker no Fedora / Linux

Pré-requisitos: Docker Engine com plugin Docker Compose, terminal e acesso às imagens do PostgreSQL e Python/Nginx pela internet na primeira execução.

```bash
cp .env.example .env
# Ajustar POSTGRES_PASSWORD em .env para uma senha de demonstração
# Banco PostgreSQL + API + interface

docker compose up --build -d
# Carrega apenas registros inteiramente fictícios, se ainda não houver pacientes
docker compose exec -T backend python -m app.seed_demo
# Testa triggers PostgreSQL sem deixar registros de teste
docker compose exec -T backend python -m app.check_postgres
```

- Aplicação: **http://localhost:8080**
- Documentação OpenAPI: **http://localhost:8080/docs**
- Healthcheck: **http://localhost:8080/health**
- A porta pode ser configurada em `.env` por `APP_PORT`.
- Alternativa automática: `bash scripts/EXECUTAR_E_VALIDAR_FEDORA.sh` inicia serviços e registra a verificação em `evidencias/`.

## Executar com Docker Desktop no Windows

O [roteiro PowerShell](docs/EXECUCAO_E_DEMONSTRACAO.md#windows-com-powershell-e-docker-desktop)
mostra como escolher uma porta livre, criar um projeto Compose isolado e carregar dados
fictícios após confirmar o banco e o volume.

A atualização de um PostgreSQL legado remove a referência opcional de atendimento à
consulta e mantém os registros das duas tabelas. Faça um backup e planeje a atualização
com o backend antigo parado. Veja [a migração no guia do backend](backend/README.md#atualizar-uma-base-postgresql-legada).

## Testes locais (sem Docker)

```bash
bash scripts/TESTAR_CODIGO_FEDORA.sh
```

Esse script cria um `backend/.venv`, instala as dependências de teste, executa pytest, valida os diagramas e (se disponível) verifica a sintaxe JS.

Os testes automatizados usam um banco **SQLite auxiliar** com FKs ativadas. Isso não substitui o `app.check_postgres` nem a verificação do Compose no computador onde será apresentado.

O [workflow de validação](.github/workflows/validacao.yml) executa os testes Python, verifica
o JavaScript e os diagramas e valida a migração, as consultas SQL e o prontuário no Chromium
contra um Compose descartável.

## Uso da API

- `GET /api/meta` — estrutura e chaves das vinte relações
- `GET /api/{tabela}` — lista paginada com filtro opcional
- `GET /api/{tabela}/{chave}` — consulta de uma tupla
- `POST /api/{tabela}` — inclusão
- `PUT/PATCH /api/{tabela}/{chave}` — alteração
- `DELETE /api/{tabela}/{chave}` — exclusão sujeita às FKs
- `GET /api/prontuario/{cpf}` — visão unificada por CPF. Use `incluir_consultas=false` para obter o resumo ao carregar o histórico paginado separadamente
- `GET /api/prontuario/{cpf}/consultas?limit=10&offset=0` — histórico paginado por data, com o profissional e o estabelecimento
- `GET /api/relatorios/*` — consultas agregadas e filtros acadêmicos

Chaves compostas na rota são separadas por vírgula (ex.: `paciente_condicao/90000000001,1,2026-01-01`). Os exemplos estão em `backend/examples/requisicoes.http`.

## Limite de utilização

Aplicação **acadêmica**, apenas com **dados fictícios**. Não há autenticação, autorização por perfil, criptografia de campo, governança de prontuário ou implantação segura na internet. **Não usar com dados reais de pacientes**. Para uso real seriam necessárias medidas de segurança, políticas LGPD, auditoria e controle de acesso.

## Saúde do serviço e diagnóstico

A API de saúde está em `http://127.0.0.1:8080/health` (ou porta indicada em `.env`). É uma rota de API que retorna JSON, **não uma tela com gráficos**. Também há um atalho "Verificar API" no menu lateral da interface.

Se não abrir, execute na raiz `bash scripts/DIAGNOSTICAR_HEALTH_FEDORA.sh` para verificar PostgreSQL, backend, Nginx, porta e logs sem apagar dados. Em especial, se o backend não estiver saudável, o Nginx pode não iniciar por conta de `depends_on`.

Para preparar as imagens Docker sem iniciar serviços: `bash scripts/PREPARAR_FEDORA.sh`. Para inicialização completa e testes: `bash scripts/EXECUTAR_E_VALIDAR_FEDORA.sh`.

A apresentação em PDF fornecida pelo grupo está em `apresentacao/`.

## Verificação e apresentação

O script `scripts/validar_entrega.py` valida campos, PKs, FKs e os dois diagramas; `backend/tests` contém os testes HTTP e SQL. Consulte `docs/DECISOES_DE_MODELAGEM.md` e `docs/ROTEIRO_APRESENTACAO.md` para defender as decisões de modelagem.
