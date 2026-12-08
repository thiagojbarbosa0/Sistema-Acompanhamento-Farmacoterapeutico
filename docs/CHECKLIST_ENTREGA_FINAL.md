# Checklist de entrega final

## Arquivos e documentação

- [ ] README explica objetivo, estrutura e execução.
- [ ] Os quatro relatórios PDF correspondem ao modelo implementado.
- [ ] Os XMLs EER e relacional abrem no diagrams.net.
- [ ] O EER foi comparado visualmente com o minimundo e o enunciado.
- [ ] O dicionário descreve corretamente PKs, FKs simples e FKs compostas.
- [ ] O `.env` não está versionado nem será enviado.

## Modelo e banco

- [ ] 20 relações presentes.
- [ ] 28 restrições de FK presentes no modelo atual.
- [ ] CPF como PK de paciente, profissional e estagiário.
- [ ] `CONTATO_EMERGENCIA`: PK = FK.
- [ ] `PACIENTE_CONDICAO`: PK composta.
- [ ] Consulta e atendimento independentes.
- [ ] Especialização profissional validada por triggers PostgreSQL.
- [ ] CHECK de executor de atendimento validado.
- [ ] FKs compostas da medição validadas.
- [ ] Limitação de participação total em `AGENDAMENTO_PARAMETRO` reconhecida.

## Execução e testes

- [ ] `bash scripts/TESTAR_CODIGO_FEDORA.sh` termina sem falhas.
- [ ] `bash scripts/validar_entrega.py` termina sem falhas.
- [ ] `node --check frontend/app.js` termina sem falhas.
- [ ] Docker Compose sobe PostgreSQL, backend e frontend.
- [ ] `/health` responde com `status: ok` e `database: postgresql`.
- [ ] `python -m app.check_postgres` passa.
- [ ] Migração PostgreSQL é testada em schema temporário.
- [ ] As oito consultas SQL executam sem erro.
- [ ] A interface e o prontuário são demonstrados com dados fictícios.

## Segurança e apresentação

- [ ] Nenhum dado real de paciente foi inserido.
- [ ] Senhas e `.env` não são exibidos nem enviados.
- [ ] O grupo sabe explicar decisões e limitações do modelo.
- [ ] A equipe sabe que `docker compose down` preserva o volume e `down -v` o apaga.
