# Roteiro de apresentação — Grupo 3

**Tempo-alvo:** aproximadamente 20 minutos. **Prioridade:** modelo EER, mapeamento relacional e demonstração. O material aprofundado está em `estudo/GUIA_COMPLETO_DE_ESTUDOS.pdf`.

| Minuto | Conteúdo | Operação de apoio |
|---|---|---|
| 0–2 | Problema/minimundo, pessoas, dados e quatro entregas | Abertura e slide de roteiro |
| 2–6 | PACIENTE central, notação Chen, compostos, idade derivada, contato fraco | EER aberto no diagrams.net |
| 6–9 | Especialização disjunta/parcial e executor com CHECK; `Utiliza`/`Tem` | EER: círculo `d` e associativas |
| 9–12 | Mapeamento: 1:N, N:N, PK=FK, especialização, duas FKs compostas | Relacional; tabelas atendimento/medicao |
| 12–14 | Arquitetura frontend → Nginx → FastAPI → SQLAlchemy → PostgreSQL | Slide do sistema |
| 14–19 | Demonstração: saúde, interface, CPF fictício, Q5 ou Q7, esquema psql | Browser e terminal |
| 19–20 | Conclusão; integridade, provas e ressalvas técnicas | Encerramento |

## Texto de abertura

> Nosso projeto parte de um minimundo de acompanhamento farmacoterapêutico, com cadastro do paciente e histórico clínico ao longo do tempo. Nosso foco foi preservar as regras desse domínio na passagem do EER para 20 relações PostgreSQL e demonstrá-las em um sistema funcional com API, frontend e consultas SQL.

## Transições de raciocínio

- **EER → relacional:** “Identificamos a regra conceitual. Aqui está sua materialização: PK, FK, CHECK ou trigger.”
- **Relacional → aplicação:** “O banco não é apenas diagrama: a API faz operações reais que obedecem às restrições.”
- **App → SQL:** “Agora vamos consultar os dados diretamente, passando das relações às respostas da etapa quatro.”

## Exemplo de demonstração

1. Iniciar antecipadamente `bash scripts/SUPER_MEGA_FEDORA.sh apresentar`.
2. Mostrar `curl -i http://127.0.0.1:8080/health` e a tela web.
3. Entrar no psql pelo contêiner `db` e mostrar `\dt`.
4. Mostrar `\d atendimento`: o CHECK de executor.
5. Mostrar `\d medicao_clinica`: as duas FKs compostas.
6. Executar `backend/sql/03_consultas_academicas.sql` (todas) ou selecionar Q5 e explicar LEFT JOIN/COUNT.
7. Abrir o prontuário de Marina e mostrar as consultas com data, profissional e local. Para demonstrar a independência, registrar uma consulta para Rafael, cujo seed inicial tem zero atendimentos.

## Perguntas antecipadas

- **Contato fraco:** por que PK = FK e não um ID separado?
- **Condição recorrente:** por que `data_inicio` na PK?
- **Medição:** por que duas FKs compostas e `id_agendamento` anulável?
- **Atendimento:** como o CHECK distingue atendimento direto e supervisionado? Como consulta e atendimento chegam ao prontuário pelo CPF?
- **Modelo versus execução:** qual regra do EER ainda não é imposta pelo banco? A participação total de `Contém` é a principal ressalva.

## Honestidade técnica e originalidade

Os XMLs editáveis que acompanham esta versão foram reconstruídos, pois os arquivos originais não vieram no ZIP recebido. Conferir com artefatos genuínos antes da entrega final. O workflow do projeto cobre API, PostgreSQL, migração, diagramas e o fluxo no Chromium. Confira a porta e a saúde da stack no ambiente da apresentação. Apenas dados fictícios devem ser mostrados.
