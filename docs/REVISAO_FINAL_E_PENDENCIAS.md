# Revisão técnica final — Sistema de Acompanhamento Farmacoterapêutico

**Grupo 3 · Projeto de Banco de Dados · CIn/UFPE · 8 de dezembro de 2026**

## Resultado da revisão

A implementação publicada possui uma base técnica consistente: 20 relações, chaves primárias simples e compostas, 28 restrições de chave estrangeira, regras `CHECK`, gatilhos PostgreSQL, API FastAPI, interface web, oito consultas SQL e execução em Docker Compose.

A separação entre `CONSULTA` e `ATENDIMENTO` está refletida no esquema, na API e nos testes. Ambos os eventos referenciam o paciente independentemente. A medição associada a agendamento usa duas FKs compostas para impedir divergência de paciente ou de parâmetro previsto.

## Ajustes deste pacote

1. **Dependências de teste:** o ambiente de teste local passa a usar as mesmas versões principais de FastAPI e SQLAlchemy do backend executado em Docker. A execução do GitHub Actions de 4/12/2026 mostrou que o job PostgreSQL/navegador passou, mas o job da API falhou porque a faixa aberta de dependências instalou FastAPI 0.165.1, cuja telemetria era incompatível com a versão de OpenTelemetry instalada. O pacote fixa FastAPI 0.115.12, SQLAlchemy 2.0.40, pytest 8.3.5 e httpx 0.28.1.
2. **Consulta de medições fora da referência:** a consulta SQL e o endpoint da API passam a tratar referências com apenas limite mínimo ou apenas limite máximo. Antes, comparações com `NULL` podiam ocultar medições fora do limite existente.
3. **Dicionário de dados:** a descrição de `MEDICAO_CLINICA` passa a distinguir FKs simples de FKs compostas, sem sugerir que cada componente da FK composta seja uma referência isolada.
4. **Teste de regressão:** é incluído um teste para os limites de referência unilaterais.

## O que foi verificado na revisão do repositório

- `CONSULTA` e `ATENDIMENTO` não possuem FK entre si na versão publicada.
- A PK de `CONTATO_EMERGENCIA` é também FK para `PACIENTE`.
- `PACIENTE_CONDICAO` utiliza PK composta por paciente, condição e data de início.
- `MEDICAO_CLINICA` possui FKs compostas para validar paciente e parâmetro do agendamento.
- A especialização profissional é protegida por triggers no PostgreSQL.
- O teste de integração PostgreSQL e navegador passou na execução de CI consultada em 4/12/2026.
- O job Python/SQLite daquela execução falhou por incompatibilidade de dependências, não por 13 falhas funcionais independentes.

## Pendências acadêmicas que exigem conferência humana

### 1. Diagrama EER

Os arquivos `.drawio.xml` presentes no repositório foram reconstruídos. Eles não são os diagramas originais do grupo. O EER foi reconstruído parcialmente a partir de relatórios, slides e esquema operacional; algumas cardinalidades e relacionamentos de apoio foram inferidos.

**Antes da entrega, compare o EER com o minimundo/enunciado e com qualquer versão original disponível.** Confira principalmente cardinalidades mínimas e máximas, participação total/parcial, especialização, entidade fraca, entidades associativas e atributos compostos. A validação automática do XML confirma estrutura e correspondência parcial, mas não prova correção conceitual.

### 2. Relatórios PDF

Os quatro relatórios e a apresentação PDF existentes foram preservados. Esta revisão não os reescreveu nem certificou página por página. Confirme que as versões entregues descrevem o mesmo modelo implementado: consulta e atendimento independentes, CPF como PK das três entidades de pessoas, PK de contato de emergência e chaves compostas atualizadas.

### 3. Regra de participação total de agendamento

O EER prevê que cada `AGENDAMENTO_MEDICAO` contenha pelo menos um tipo de parâmetro. Uma FK comum não garante essa regra, pois a associação é inserida depois do agendamento. A limitação permanece documentada; não declare que o banco a impõe se não houver mecanismo adicional implementado.

### 4. Uso clínico e segurança

O sistema é uma demonstração acadêmica com dados fictícios. Não possui autenticação, autorização por perfil, trilha de auditoria de prontuário ou controles adequados para uso clínico real. Não cadastrar dados reais de pacientes.

## Critério de conclusão

A entrega técnica estará revisada quando os testes locais passarem, o fluxo PostgreSQL/Docker for executado no computador da apresentação, as oito consultas forem executadas e as pendências de EER/PDF forem conferidas com os documentos originais da disciplina.
