# SISTEMA DE ACOMPANHAMENTO FARMACOTERAPÊUTICO

**Guia definitivo de estudo e defesa técnica | Banco de Dados | Grupo 3 | CIn/UFPE**

**EER · mapeamento relacional · PostgreSQL · SQL · FastAPI · Docker · demonstração · questões com gabarito**

Versão de revisão: 28 de novembro de 2026. Material de formação para o grupo; não é um manual clínico.

> **Premissa de fidelidade:** a explicação do projeto abaixo foi conferida com a apresentação de 18 páginas, com os relatórios das quatro etapas, com `backend/app/schema.py`, `backend/sql/02_integrity.sql`, `backend/sql/03_consultas_academicas.sql` e com os scripts distribuídos. As explicações teóricas e os exercícios adicionais são didáticos. Os diagramas `.drawio.xml` presentes na versão corrigida foram **reconstruídos** a partir das fontes disponíveis; não são os arquivos originais e requerem conferência visual antes da entrega.

---

# Como estudar este material

Este documento foi escrito para alguém que precisa **entender o projeto a ponto de defendê-lo**, não apenas repetir a fala dos slides. Recomenda-se uma leitura completa, uma execução prática no Fedora e depois revisão por perguntas de banca. O propósito é conseguir apontar no modelo **o que foi representado**, mostrar **como virou tabela**, indicar **qual restrição faz a regra ser respeitada** e, quando isso não ocorrer, reconhecê-lo precisamente.

**Quatro competências para a apresentação:** (1) apresentar o minimundo; (2) justificar chaves, cardinalidades e especializações; (3) executar SQL/CRUD e explicar resultados; (4) diagnosticar a arquitetura em caso de falha.

**Ordem de estudo:** capítulos 1–6 (conceitual e relacional), 7–10 (integridade e consultas), 11–13 (programa, testes, Fedora), 14–17 (demonstração, perguntas, exercícios e revisão). O apêndice contém o catálogo técnico completo, produzido a partir do esquema SQLAlchemy.

**Validação:** a suíte SQLite cobre o contrato da API. Os testes de integridade e de migração exigem PostgreSQL. O workflow também testa o prontuário com Chromium e a stack Compose.


# 1. O sistema em uma página

O **minimundo** é o acompanhamento farmacoterapêutico: organizar informações do paciente, dos profissionais envolvidos, dos medicamentos e da evolução clínica ao longo do tempo. Não se trata apenas de um cadastro; existem **eventos recorrentes**, **vínculos entre pessoas e itens clínicos**, **restrições de supervisão** e **dados que só fazem sentido associados a outra entidade**.

O grupo entregou quatro etapas cumulativas:

| Etapa | Artefato | Questão respondida |
|---|---|---|
| 1 | EER na notação de Chen | Quais entidades, atributos e relacionamentos existem no mundo descrito? |
| 2 | Modelo relacional, 20 relações | Como o EER é transformado em PK, FK e tabelas? |
| 3 | PostgreSQL 16 e API FastAPI/SQLAlchemy | Como armazenar e validar os dados de modo executável? |
| 4 | Interface web e oito consultas SQL | Como usar e demonstrar os dados e relacionamentos? |

**Caminho de uma requisição:** navegador → Nginx → FastAPI → SQLAlchemy → PostgreSQL → resposta JSON → interface. O frontend não acessa o banco diretamente; a API é a camada entre os dois.

**Números que importam:** 13 entidades fortes mencionadas nos slides; 22 relacionamentos no EER da apresentação; 20 tabelas no mapeamento; 28 restrições de FK no esquema; 30 setas de FK no desenho relacional (duas restrições têm duas colunas); 8 consultas SQL na Etapa 4. São métricas de representações diferentes, portanto não devem ser somadas.

**Exemplo central:** o paciente `00000000001` é fictício e pode ter consulta, atendimento supervisionado, medição, medicamento em uso, agendamento, contato de emergência e condição clínica. Isso conecta as áreas do minimundo e justifica a centralidade de `PACIENTE` no EER.

**Demonstração ideal:** abrir o painel; consultar um paciente fictício; mostrar `\dt`/`\d paciente` no psql; executar uma consulta com JOIN e uma com LEFT JOIN/COUNT; explicar a PK composta de `paciente_condicao`; mostrar um teste de integridade; fechar com `/health` e evidências.


# 2. O minimundo e suas regras

## 2.1. Pessoas

- **Paciente:** ficha cadastral, dados sociodemográficos, endereço e histórico clínico. No projeto, usa CPF como chave primária.
- **Profissional de saúde:** possui identificação, número e conselho de registro. Pode atender, agendar, cadastrar tipos de parâmetro e supervisionar estagiário.
- **Estagiário:** pode executar atendimento, mas nesse caso deve haver profissional supervisor.

## 2.2. Processos de acompanhamento

- **Consulta:** ocorrência relacionada a um paciente, profissional e estabelecimento.
- **Atendimento:** ocorrência realizada por profissional **ou** por estagiário supervisionado, com referência direta ao paciente.
- **Agendamento de medição:** pertence a paciente e profissional, prevê data, horário e situação (`pendente`, `realizado`, `cancelado`). Pode conter vários tipos de parâmetro, e um parâmetro pode figurar em vários agendamentos.
- **Medição clínica:** valor observado para determinado parâmetro e paciente. Pode existir sem agendamento (medição avulsa).
- **Uso de medicamento:** episódio datado que liga paciente a medicamento, com dose, forma, frequência, via e datas de início/término. O mesmo paciente pode registrar mais de um episódio de uso do mesmo remédio.
- **Condição de saúde:** uma condição do catálogo pode ocorrer em vários pacientes; no mesmo paciente, podem existir episódios separados pela data inicial.
- **Reação alérgica:** pertence a paciente e pode ou não estar associada a medicamento identificado.
- **Resultado de exame:** registro textual vinculado a paciente.

## 2.3. Classifique uma regra antes de implementá-la

| Regra | Mecanismo do projeto | Observação importante |
|---|---|---|
| Um CPF identifica uma pessoa em sua tabela | PK + formato/validação | Só o comprimento/formato é verificado: não há cálculo de dígitos verificadores de CPF. |
| Contato existe para um paciente | PK = FK em `contato_emergencia` | O modelo permite **zero ou um** contato por paciente; não obriga todo paciente a ter contato. |
| Atendimento tem exatamente um modo de execução | `CHECK` em `atendimento` | Exige executor profissional exclusivo **ou** estagiário com supervisor. |
| Subclasse deve combinar com o conselho | Trigger PL/pgSQL | CRM/CRF/COREN e impossibilidade de duas subclasses para o mesmo profissional. |
| Medição agendada deve ser do paciente e parâmetro previstos | Duas FKs compostas em `medicao_clinica` | Funciona quando `id_agendamento` não é nulo. |
| Todo agendamento prevê ao menos um parâmetro | Participação total no **EER** | **Não é garantida integralmente pelo esquema físico atual**: inserir agendamento e ligação ocorre em operações distintas. |
| Consulta e atendimento têm existência independente | FKs próprias para paciente | Os dois eventos podem ser cadastrados e recuperados separadamente pelo CPF. |
| Idade é calculada | Derivação na API | Evita armazenar idade desatualizada. |

**Distinção de prova:** cardinalidade expressa quantos objetos se associam; participação total expressa se a associação é obrigatória para todas as ocorrências. Uma FK na tabela do lado N costuma refletir 1:N, mas não impõe, por si só, que o lado 1 tenha pelo menos um filho.


# 3. EER: leitura da notação de Chen

| Símbolo | Significado | Caso do projeto |
|---|---|---|
| Retângulo | Entidade | `PACIENTE` |
| Retângulo duplo | Entidade fraca | `CONTATO_EMERGENCIA` |
| Losango | Relacionamento | `Agenda`, `Define`, `Realiza` |
| Losango duplo | Relacionamento identificador | `Contato de` |
| Retângulo envolvendo losango | Entidade associativa | `Utiliza` e `Tem` |
| Elipse | Atributo | `nome_completo` |
| Elipse com subelipses | Atributo composto | `endereco_completo` |
| Elipse tracejada | Atributo derivado | `idade` |
| Sublinhado | Identificador | `cpf` |
| Sublinhado tracejado | Discriminador de ocorrência | `data_inicio` no relacionamento `Tem` |
| Linha dupla | Participação total | Lado de contato na identificação; lado do agendamento em `Contém` |
| Círculo `d` | Especialização disjunta | `MEDICO` / `FARMACEUTICO` / `ENFERMEIRO` |

## 3.1. Por que `PACIENTE` está no centro?

É a principal entidade de agregação de histórico: consultas, atendimentos, medições, usos, condições, alergias, exames e agendamentos apontam para ela. A apresentação divide visualmente as outras entidades em atendimento, medições, farmacoterapia e histórico clínico. Centralidade no diagrama é **escolha de organização visual**, não regra obrigatória do EER.

## 3.2. Atributos compostos

O paciente tem grupos de atributos como `ficha_cadastro`, `endereco_completo` e `dados_sociodemograficos`. No desenho conceitual, servem para organizar atributos; no banco, seus componentes viram **colunas atômicas** de `paciente`. Não existe tabela separada para cada atributo composto no mapeamento adotado. Exemplos: `logradouro`, `numero_endereco`, `bairro`, `cidade`, `estado`, `cep`.

## 3.3. Atributo derivado: idade

Idade varia com a data atual. Armazená-la exigiria atualização periódica e criaria anomalia. O banco armazena `data_nascimento`; a rota `GET /api/prontuario/{cpf}` calcula a idade a partir da data atual. Em SQL PostgreSQL, uma forma didática de obtê-la é `EXTRACT(YEAR FROM age(CURRENT_DATE, data_nascimento))`, mas essa expressão **não é a implementação atual da API**.

## 3.4. Entidade fraca e identificação

`CONTATO_EMERGENCIA` não possui identidade independente do paciente neste desenho. O contato usa a chave do dono (`cpf_paciente`) tanto como PK quanto como FK. Isso impõe **no máximo um** registro de contato por paciente. **Não confunda:** a existência de FK evita contato sem paciente; a existência de PK em `cpf_paciente` impede dois contatos para o mesmo paciente.

## 3.5. Entidade associativa e repetição temporal

`Utiliza` representa o N:N paciente–medicamento, mas carrega atributos próprios e episódios repetidos. Por isso foi mapeado como `uso_medicamento` com `id_uso`. Já `Tem` representa paciente–condição, identificando cada episódio por `(cpf_paciente, id_condicao, data_inicio)`. Em uma questão de prova, você deve conseguir explicar por que **apenas o par CPF + condição não basta** para recorrências.

## 3.6. Especialização parcial e disjunta

`PROFISSIONAL_SAUDE` tem especialização em `MEDICO`, `FARMACEUTICO` e `ENFERMEIRO`. Ela é **disjunta**: não se espera que um registro da superclasse pertença a duas subclasses. É **parcial**: profissionais de outros conselhos podem ficar somente na superclasse. O atributo discriminador adotado é `conselho_registro`, e triggers conferem compatibilidade com CRM/CRF/COREN.

## 3.7. Limite das cardinalidades

O EER não expressa, apenas com números 1/N, a regra de atendimento “profissional sozinho **ou** estagiário com supervisor”. A apresentação usa uma nota tracejada. A materialização no banco é o `CHECK ck_atendimento_executor`. Saber **onde termina o modelo visual e começam as restrições adicionais** é um ponto forte de defesa.


# 4. Do EER ao relacional: algoritmo aplicado

O grupo declara o algoritmo estudado em aula; a numeração usada nos slides é preservada aqui.

**Etapa 1 — Entidades fortes.** Para cada entidade forte, criar uma relação com os atributos simples e uma chave primária. Exemplos: `PACIENTE(cpf, nome_completo, ...)`, `MEDICAMENTO(id_medicamento, nome_medicamento)`, `CONSULTA(id_consulta, ...)`. Segundo a apresentação, havia 13 entidades fortes no EER.

**Etapa 2 — Entidades fracas.** Incluir a chave do proprietário como FK; a PK incorpora a chave do proprietário e, quando necessário, uma chave parcial. Aqui `CONTATO_EMERGENCIA` é 1:0..1, logo a PK é simplesmente `cpf_paciente` (também FK) e não há discriminador próprio.

**Etapa 4 — Relacionamentos binários 1:N.** A FK costuma ser colocada no lado N. Exemplo: cada `consulta` referencia um `paciente` por `cpf_paciente`. Se a participação for total no lado N, a FK pode ser `NOT NULL`; o conceito de participação se reflete nas restrições aceitas.

**Etapa 5 — Relacionamentos N:N.** Criar tabela própria com as FKs dos participantes e os atributos do relacionamento. Em `agendamento_parametro`, a PK é `(id_agendamento, id_tipo_parametro)`. Em `paciente_condicao`, há atributo temporal `data_inicio` na PK. Em `uso_medicamento`, o projeto escolheu um ID de episódio: `id_uso`.

**Etapa 8 — Especialização.** Criar tabela de superclasse (`profissional_saude`) e uma por subclasse (`medico`, `farmaceutico`, `enfermeiro`) usando PK = FK `cpf_profissional`. O PostgreSQL usa triggers para preservar exclusividade e consistência do conselho.

**Compostos e derivados.** Compostos são desdobrados em colunas simples; derivados podem ser calculados e não armazenados. Assim, `idade` não aparece em `paciente` como coluna.

### Exemplo resolvido: mapear `PACIENTE` — `Tem` — `CONDICAO_SAUDE`

1. Identificar entidades: `PACIENTE` e `CONDICAO_SAUDE`, cada uma com PK.
2. Identificar a cardinalidade N:N: um paciente pode ter várias condições e uma condição aparecer em vários pacientes.
3. Acrescentar o conceito de episódio: a mesma condição pode voltar em outra data.
4. Criar `PACIENTE_CONDICAO(cpf_paciente, id_condicao, data_inicio)`.
5. Definir PK composta com as três colunas e FKs para `paciente` e `condicao_saude`.
6. Resultado: para o mesmo CPF e condição, duas datas distintas são permitidas; **a mesma tripla** não pode repetir.

### Exemplo resolvido: medição vinculada a agendamento

Uma medição deve referir-se ao CPF e ao parâmetro realmente previstos. A FK isolada para o agendamento seria insuficiente para esse controle. O esquema usa duas FKs compostas, explicadas no capítulo 6. Uma falha comum é acreditar que “há FK” e, por isso, a semântica inteira está validada; depende das **colunas** que compõem a FK.


# 5. Catálogo das 20 relações

Esta tabela foi produzida a partir dos objetos `Table` em `backend/app/schema.py`. As FKs incluem referências simples e compostas; uma tabela pode ter mais de uma FK apontando para a mesma relação porque a pessoa assume **papéis diferentes**.

**Legenda:** PK = chave primária; FK = chave estrangeira; `→` indica tabela referenciada. O número de FKs no esquema é contado em **restrições**, e não em colunas componentes.


| Relação | PK | FKs (destinos) | Papel no sistema |
|---|---|---|---|
| `agendamento_medicao` | `id_agendamento` | paciente, profissional_saude | Agenda de parâmetros clínicos para paciente |
| `agendamento_parametro` | `id_agendamento, id_tipo_parametro` | agendamento_medicao, tipo_parametro | Associação N:N de agenda e parâmetro |
| `atendimento` | `id_atendimento` | estagiario, paciente, profissional_saude | Registro de execução ou supervisão |
| `condicao_saude` | `id_condicao` | — | Catálogo de condições clínicas |
| `consulta` | `id_consulta` | estabelecimento_saude, paciente, profissional_saude | Consulta vinculada a paciente, profissional e local |
| `contato_emergencia` | `cpf_paciente` | paciente | Contato dependente do paciente |
| `enfermeiro` | `cpf_profissional` | profissional_saude | Subclasse de profissional (COREN) |
| `estabelecimento_saude` | `id_estabelecimento` | — | Locais de atendimento |
| `estagiario` | `cpf` | — | Pessoa em formação que pode executar atendimento |
| `farmaceutico` | `cpf_profissional` | profissional_saude | Subclasse de profissional (CRF) |
| `medicamento` | `id_medicamento` | — | Catálogo de medicamentos |
| `medicao_clinica` | `id_medicao` | agendamento_medicao, agendamento_parametro, paciente, tipo_parametro | Medição observada; opcionalmente agendada |
| `medico` | `cpf_profissional` | profissional_saude | Subclasse de profissional (CRM) |
| `paciente` | `cpf` | — | Cadastro e dados sociodemográficos |
| `paciente_condicao` | `cpf_paciente, id_condicao, data_inicio` | condicao_saude, paciente | Episódios de condição por paciente |
| `profissional_saude` | `cpf` | — | Superclasse de profissionais com conselho |
| `reacao_alergica` | `id_reacao` | medicamento, paciente | Reação associada a paciente e opcionalmente medicamento |
| `resultado_exame` | `id_resultado` | paciente | Resultado textual de exame por paciente |
| `tipo_parametro` | `id_tipo_parametro` | profissional_saude | Catálogo de parâmetros e referências |
| `uso_medicamento` | `id_uso` | medicamento, paciente, profissional_saude | Episódios de uso de medicamento |


## 5.1. Quais tabelas são catálogo, pessoa, evento ou associação?

**Pessoas:** `paciente`, `profissional_saude`, `estagiario`, com CPF como PK; e as subclasses `medico`, `farmaceutico`, `enfermeiro` com PK = FK. **Dependente:** `contato_emergencia`. **Catálogos:** `medicamento`, `condicao_saude`, `tipo_parametro`, `estabelecimento_saude`. **Eventos:** `consulta`, `atendimento`, `agendamento_medicao`, `medicao_clinica`, `reacao_alergica`, `resultado_exame`. **Associações/episódios:** `agendamento_parametro`, `paciente_condicao`, `uso_medicamento`.

A classificação é pedagógica: por exemplo, `uso_medicamento` tem identificação de evento e comportamento de associativa N:N; não é necessário forçá-lo a apenas uma categoria.

## 5.2. Por que há exatamente 20 tabelas?

O resultado decorre do mapeamento, não de uma exigência arbitrária. Entidades fortes geram tabelas; a entidade fraca ganha relação; N:N ganha tabela associativa; especializações disjuntas tornam-se tabelas-filhas. O resumo numérico dos slides não fornece uma decomposição aritmética única sem cuidado, porque algumas associativas/entidades e etapas de especialização são contadas de formas diferentes no EER. Para defesa, mostre **o conjunto real de 20 relações** e as etapas de mapeamento, não uma soma improvisada.

## 5.3. Por que CPF como chave natural?

Foi escolha do grupo em função do minimundo que exige CPF das pessoas. Evita criar um ID adicional para cada paciente/profissional/estagiário. **Ressalva:** uma chave natural pode mudar/corrigir-se e concentra identificadores pessoais; em um sistema real seria razoável avaliar chaves substitutas e proteção de dados. Aqui vale justificar a opção escolhida, sem tratá-la como regra universal de modelagem.


# 6. Chaves estrangeiras, CHECK, UNIQUE e triggers

## 6.1. Quatro perguntas fundamentais

1. **PK:** qual combinação identifica um registro? Deve ser única e não nula.
2. **FK:** o valor existente aponta para uma linha válida de outra relação? Normalmente permite `NULL` quando a coluna é opcional.
3. **CHECK:** que condição deve ser verdadeira para os valores da **própria linha**?
4. **Trigger:** qual regra precisa consultar outras linhas/tabelas ou reagir a inserções/alterações?

**Exemplo:** `atendimento` tem `id_atendimento` como PK e FKs para as pessoas que participam do atendimento. O `CHECK` de executor garante que exatamente um padrão permitido esteja presente.

## 6.2. Regra de executor em atendimento

No esquema, a condição do `CHECK ck_atendimento_executor` permite apenas:

- **Cenário A:** `cpf_profissional_realiza IS NOT NULL`, `cpf_estagiario IS NULL`, `cpf_profissional_supervisiona IS NULL`.
- **Cenário B:** `cpf_profissional_realiza IS NULL`, `cpf_estagiario IS NOT NULL`, `cpf_profissional_supervisiona IS NOT NULL`.

O banco rejeita “ninguém atendeu”, “ambos executaram” e “estagiário sem supervisor”. O `CHECK` não verifica sozinho se supervisor possui qualificação adequada; só exige referência a profissional existente.

## 6.3. Medição: duas FKs compostas

`medicao_clinica` possui `id_agendamento` opcional. Quando ele está informado, o banco valida:

```sql
FOREIGN KEY (id_agendamento, id_tipo_parametro)
  REFERENCES agendamento_parametro(id_agendamento, id_tipo_parametro);

FOREIGN KEY (id_agendamento, cpf_paciente)
  REFERENCES agendamento_medicao(id_agendamento, cpf_paciente);
```

A segunda FK exige uma `UNIQUE(id_agendamento, cpf_paciente)` na tabela alvo, além da PK usual em `id_agendamento`. O primeiro par impede aferir parâmetro não previsto; o segundo impede registrar o valor em CPF diferente do paciente agendado. Quando `id_agendamento` é nulo, a medição é avulsa e as FKs compostas não forçam participação em agenda.

**Pergunta provável:** “Por que as 30 setas não significam 30 FKs?” Porque há 28 **restrições de FK**, duas delas formadas por **duas colunas**. Para contar restrições, examine `ForeignKeyConstraint`; para contar linhas/setas no desenho, o número pode ser outro.

## 6.4. Triggers PostgreSQL

O arquivo `backend/sql/02_integrity.sql` define funções e triggers para: validar a subclasse do profissional na inclusão e alteração e rejeitar mudança incompatível de conselho.

Em `backend/app/db.py`, a rotina de startup cria as tabelas e registra as funções/triggers. O erro previamente encontrado (`incomplete placeholder: '%'`) vinha da execução do SQL PL/pgSQL com `%` por `exec_driver_sql`; a versão corrigida usa `conn.execute(text(executable))`. O `%` é válido no `RAISE EXCEPTION` do PostgreSQL; o problema era a interpretação do driver.

**Conceito de transação:** `engine.begin()` abre uma transação que é confirmada se terminar sem erro e revertida se houver exceção. `check_postgres.py` executa verificações de integridade em transação com rollback para não deixar registros de teste.

## 6.5. O que o projeto garante e o que não garante

| Garantia | Situação real |
|---|---|
| PK/FK nas 20 relações | Declaradas no modelo e verificadas estaticamente |
| Exatamente um padrão válido de executor | CHECK declarado |
| Subclasses coerentes com CRM/CRF/COREN | Triggers declarados; teste real requer PostgreSQL |
| Mesmo paciente/parâmetro em medição agendada | FKs compostas declaradas |
| Um contato por paciente no máximo | PK = FK |
| Pelo menos um parâmetro em **todo** agendamento | Previsto no EER, **não totalmente imposto** no banco |
| CPF matematicamente válido | **Não**: só 11 dígitos/formato são verificados |
| Prontuário clínico seguro para produção | **Não**: faltam autenticação/autorização e controles LGPD |

**Resposta madura ao professor:** dizer exatamente a regra, a evidência no SQL e o limite. Não confunda “a aplicação permite cadastrar” com “o banco garante a regra de negócio em todos os caminhos”.


# 7. SQL: fundamentos aplicados ao projeto

## 7.1. Ordem lógica de leitura

Em termos conceituais, pense: `FROM`/`JOIN` escolhe as fontes, `WHERE` filtra linhas, `GROUP BY` agrupa, `HAVING` filtra grupos, `SELECT` calcula projeções e `ORDER BY` ordena o resultado. A ordem textual é diferente da ordem lógica; o otimizador pode executar um plano físico distinto.

## 7.2. INNER JOIN versus LEFT JOIN

```sql
SELECT p.nome_completo, c.id_consulta
FROM paciente p
JOIN consulta c ON c.cpf_paciente = p.cpf;
```

`JOIN` (INNER) retorna apenas pacientes com consulta correspondente. Já:

```sql
SELECT p.nome_completo, COUNT(c.id_consulta) AS total
FROM paciente p
LEFT JOIN consulta c ON c.cpf_paciente = p.cpf
GROUP BY p.cpf, p.nome_completo;
```

`LEFT JOIN` preserva pacientes sem consultas; `COUNT(c.id_consulta)` resulta **zero** nesses casos. **Armadilha:** `COUNT(*)` contaria a linha preservada do paciente mesmo quando nenhuma consulta existe, resultando 1; por isso conte uma coluna da tabela da direita.

## 7.3. WHERE e HAVING

`WHERE` filtra registros antes do agrupamento. `HAVING` filtra grupos agregados. Exemplo adicional (didático, não uma das Q1–Q8):

```sql
SELECT cpf_paciente, COUNT(*) AS total
FROM consulta
GROUP BY cpf_paciente
HAVING COUNT(*) >= 2;
```

## 7.4. NULL, IS NULL e ausência de associação

`NULL` não é igual a zero, nem a string vazia. Use `IS NULL` ou `IS NOT NULL`, nunca `= NULL`. Em `uso_medicamento`, término efetivo `NULL` significa que não há encerramento efetivo registrado; o relatório de tratamento ativo **também confere datas**.

## 7.5. SELECT, UPDATE, DELETE e transação

Para demonstração pública prefira `SELECT`, pois não altera dados. Se precisar mostrar inserção/exclusão, use dados fictícios e uma transação com `ROLLBACK`:

```sql
BEGIN;
-- comandos de teste com dados exclusivamente fictícios
ROLLBACK;
```

**Nota:** certos comandos DDL ou scripts auxiliares podem ter efeitos fora do escopo de uma transação; confirme antes de testar. O comando `docker compose down -v` remove o volume do banco e não deve ser usado para encerrar uma apresentação.

## 7.6. SQL direto versus SQLAlchemy

`backend/sql/03_consultas_academicas.sql` contém os oito `SELECT` exigidos. Já `backend/app/main.py` implementa relatórios e CRUD por expressões SQLAlchemy, que geram SQL para o banco. As duas abordagens não precisam ter textos idênticos para representar operações equivalentes, e nem todas as Q1–Q8 possuem rota dedicada.


# 8. As oito consultas oficiais, explicadas linha por linha

Os blocos SQL abaixo são reproduções do arquivo `backend/sql/03_consultas_academicas.sql` da entrega. As observações são explicações didáticas do seu comportamento, não alterações das consultas.


## Q1 — Evolução cronológica das medições de um paciente.

```sql
SELECT m.id_medicao, t.nome_tipo AS parametro, m.valor, t.unidade_medida,
       m.data_hora, m.id_agendamento
FROM medicao_clinica m JOIN tipo_parametro t ON t.id_tipo_parametro = m.id_tipo_parametro
WHERE m.cpf_paciente = '00000000001'
ORDER BY m.data_hora DESC;
```

**O que esta consulta faz.** Uma medição possui parâmetro; o JOIN encontra o nome e unidade. O CPF restringe o paciente. `ORDER BY m.data_hora DESC` põe as mais recentes primeiro.

**Ponto para defender.** Em um banco com os CPFs fictícios de demonstração. Sem o seed, a consulta pode retornar zero linhas; isso não é, por si só, erro SQL.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


## Q2 — Valores fora da referência configurada, via JOIN triplo.

```sql
SELECT p.nome_completo, t.nome_tipo, m.valor, t.valor_ref_min, t.valor_ref_max, m.data_hora
FROM medicao_clinica m
JOIN paciente p ON p.cpf = m.cpf_paciente
JOIN tipo_parametro t ON t.id_tipo_parametro = m.id_tipo_parametro
WHERE m.valor < t.valor_ref_min OR m.valor > t.valor_ref_max
ORDER BY m.data_hora DESC;
```

**O que esta consulta faz.** Compara valor observado com mínimo/máximo cadastrados. Os JOINs recuperam paciente e tipo de parâmetro. Um limite nulo não é “fora da faixa” nessa comparação, por causa da lógica de NULL.

**Ponto para defender.** Faixas configuradas no seed são apenas demonstrativas; o resultado NÃO deve ser usado como interpretação clínica.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


## Q3 — Medicamentos em uso (recorte temporal de dois períodos).

```sql
SELECT p.nome_completo, med.nome_medicamento, u.dose_prescrita, u.frequencia_uso, u.data_inicio
FROM uso_medicamento u
JOIN medicamento med ON med.id_medicamento = u.id_medicamento
JOIN paciente p ON p.cpf = u.cpf_paciente
WHERE u.data_inicio <= CURRENT_DATE
  AND (u.data_termino_prevista IS NULL OR u.data_termino_prevista >= CURRENT_DATE)
  AND u.data_termino_efetiva IS NULL; -- registro com término efetivo é encerrado
```

**O que esta consulta faz.** Um uso é considerado ativo quando já começou, não possui término efetivo registrado e o término previsto não passou (ou não existe). A condição temporal usa `CURRENT_DATE`.

**Ponto para defender.** Não basta verificar apenas se `data_termino_efetiva IS NULL`: um tratamento com data prevista vencida não passa no filtro.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


## Q4 — Agendamentos com paciente, profissional e tipo de parâmetro a aferir.

```sql
SELECT a.id_agendamento, a.data_prevista, a.horario_previsto,
       p.nome_completo AS paciente, prof.nome_completo AS profissional, t.nome_tipo
FROM agendamento_medicao a
JOIN paciente p ON p.cpf = a.cpf_paciente
JOIN profissional_saude prof ON prof.cpf = a.cpf_profissional
LEFT JOIN agendamento_parametro ap ON ap.id_agendamento = a.id_agendamento
LEFT JOIN tipo_parametro t ON t.id_tipo_parametro = ap.id_tipo_parametro
WHERE a.status = 'pendente'
ORDER BY a.data_prevista, a.horario_previsto;
```

**O que esta consulta faz.** O filtro `status = pendente` escolhe agendas pendentes; os JOINs trazem nomes. Os dois LEFT JOINs dão acesso aos parâmetros e preservam agenda sem parâmetro cadastrado.

**Ponto para defender.** Uma mesma agenda pode aparecer em mais de uma linha, uma por tipo de parâmetro; isso não significa agendamentos duplicados.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


## Q5 — Quantidade de consultas por estabelecimento (inclui locais sem consultas).

```sql
SELECT e.nome_estabelecimento, COUNT(c.id_consulta) AS numero_consultas
FROM estabelecimento_saude e
LEFT JOIN consulta c ON c.id_estabelecimento = e.id_estabelecimento
GROUP BY e.id_estabelecimento, e.nome_estabelecimento
ORDER BY numero_consultas DESC;
```

**O que esta consulta faz.** O LEFT JOIN preserva estabelecimentos sem consulta. `GROUP BY` define um grupo por estabelecimento e `COUNT(c.id_consulta)` conta só consultas existentes.

**Ponto para defender.** `COUNT(*)` não seria equivalente aqui, porque produziria 1 mesmo para estabelecimento sem consulta.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


## Q6 — Condições de saúde por paciente; recorrências separadas por data.

```sql
SELECT p.nome_completo, cs.nome_condicao, cs.tipo_condicao, pc.data_inicio
FROM paciente_condicao pc
JOIN paciente p ON p.cpf = pc.cpf_paciente
JOIN condicao_saude cs ON cs.id_condicao = pc.id_condicao
ORDER BY p.nome_completo, pc.data_inicio DESC;
```

**O que esta consulta faz.** A tabela associativa liga o paciente a uma condição específica em uma data. Assim, recorrências do mesmo par CPF/condição são registradas sem sobrescrever episódios.

**Ponto para defender.** O campo `data_inicio` é parte da PK composta; não deve ser descartado ao identificar uma linha.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


## Q7 — Atendimentos realizados por estagiários e seus supervisores.

```sql
SELECT a.id_atendimento,p.nome_completo AS paciente,
       e.nome_completo AS estagiario,prof.nome_completo AS supervisor,
       a.data_atendimento
FROM atendimento a
JOIN paciente p ON p.cpf = a.cpf_paciente
JOIN estagiario e ON e.cpf = a.cpf_estagiario
JOIN profissional_saude prof ON prof.cpf = a.cpf_profissional_supervisiona;
```

**O que esta consulta faz.** A consulta seleciona apenas atendimentos com estagiário e supervisor existentes, usando INNER JOIN nas duas referências.

**Ponto para defender.** O CHECK de executor obriga supervisor para atendimento de estagiário; atendimentos realizados diretamente por profissional não entram no resultado.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


## Q8 — Pacientes com número de tratamentos registrados (inclusive zero).

```sql
SELECT p.cpf,p.nome_completo,COUNT(u.id_uso) AS episodios_tratamento
FROM paciente p
LEFT JOIN uso_medicamento u ON u.cpf_paciente = p.cpf
GROUP BY p.cpf,p.nome_completo
ORDER BY episodios_tratamento DESC;
```

**O que esta consulta faz.** O LEFT JOIN preserva todos os pacientes, inclusive sem uso. `COUNT(u.id_uso)` soma episódios, não quantidade de medicamentos distintos.

**Ponto para defender.** Se o mesmo medicamento for usado em dois períodos diferentes, serão contados dois episódios.

**O que perguntar a si mesmo:** quais relações entram, por que cada JOIN é necessário, o que a condição WHERE remove e o que acontece se alguma FK opcional for NULL?


# 9. Consultas adicionais para treino (não fazem parte das oito oficiais)

### T1. Encontrar pacientes sem consulta registrada

```sql
SELECT p.cpf, p.nome_completo
FROM paciente p
WHERE NOT EXISTS (
  SELECT 1 FROM consulta c WHERE c.cpf_paciente = p.cpf
);
```

**Raciocínio:** a subconsulta correlacionada pergunta se existe consulta daquele CPF; `NOT EXISTS` seleciona quem não possui nenhuma. Alternativa: LEFT JOIN + `WHERE c.id_consulta IS NULL`.

### T2. Quantidade de medições por tipo

```sql
SELECT t.nome_tipo, COUNT(m.id_medicao) AS total
FROM tipo_parametro t
LEFT JOIN medicao_clinica m
  ON m.id_tipo_parametro = t.id_tipo_parametro
GROUP BY t.id_tipo_parametro, t.nome_tipo
ORDER BY total DESC;
```

**Raciocínio:** preserva parâmetros sem medição e conta apenas medições existentes.

### T3. Pacientes com pelo menos dois episódios de uso

```sql
SELECT p.cpf, p.nome_completo, COUNT(u.id_uso) AS episodios
FROM paciente p
JOIN uso_medicamento u ON u.cpf_paciente = p.cpf
GROUP BY p.cpf, p.nome_completo
HAVING COUNT(u.id_uso) >= 2;
```

**Raciocínio:** `HAVING` filtra depois da contagem. O JOIN remove pacientes sem uso, mas isso é irrelevante quando exigimos pelo menos dois.

### T4. Consultas no histórico de um paciente

```sql
SELECT c.id_consulta, c.data_realizacao, p.nome_completo
FROM consulta c
JOIN profissional_saude p ON p.cpf = c.cpf_profissional
WHERE c.cpf_paciente = '00000000001'
ORDER BY c.data_realizacao DESC, c.id_consulta DESC;
```

**Raciocínio:** a busca filtra as consultas pelo CPF do paciente. O profissional vem da FK registrada na própria consulta.

### T5. Parâmetros programados por agendamento

```sql
SELECT a.id_agendamento, t.nome_tipo
FROM agendamento_medicao a
JOIN agendamento_parametro ap
  ON ap.id_agendamento = a.id_agendamento
JOIN tipo_parametro t
  ON t.id_tipo_parametro = ap.id_tipo_parametro
ORDER BY a.id_agendamento, t.nome_tipo;
```

**Raciocínio:** transita pela tabela associativa N:N.

### T6. Quantidade de condições distintas por paciente

```sql
SELECT p.cpf, p.nome_completo,
       COUNT(DISTINCT pc.id_condicao) AS condicoes_distintas
FROM paciente p
LEFT JOIN paciente_condicao pc ON pc.cpf_paciente = p.cpf
GROUP BY p.cpf, p.nome_completo;
```

**Raciocínio:** `COUNT(DISTINCT)` conta doenças diferentes, não episódios; é distinto de `COUNT(*)` sobre `paciente_condicao`.

### T7. Medições avulsas

```sql
SELECT id_medicao, cpf_paciente, valor, data_hora
FROM medicao_clinica
WHERE id_agendamento IS NULL
ORDER BY data_hora DESC;
```

**Raciocínio:** a nulidade do agendamento é uma escolha de domínio prevista pelo modelo.

### T8. Reações sem medicamento identificado

```sql
SELECT id_reacao, cpf_paciente, descricao_reacao
FROM reacao_alergica
WHERE id_medicamento IS NULL;
```

**Raciocínio:** a associação com o medicamento é opcional; não confunda esse `NULL` com reação inexistente.


# 10. Arquitetura e funcionamento do programa

## 10.1. Da tela ao banco

- `frontend/index.html` organiza a interface; `frontend/styles.css` define a apresentação; `frontend/app.js` faz chamadas HTTP com `fetch`.
- `nginx.conf` entrega os arquivos estáticos e encaminha `/api`, `/docs`, `/health` e OpenAPI ao backend.
- `backend/app/main.py` define as rotas FastAPI; `backend/app/schema.py` descreve relações, campos e restrições SQLAlchemy; `backend/app/db.py` configura a conexão e aplica triggers na inicialização.
- PostgreSQL 16 persiste as tabelas. `docker-compose.yml` define os serviços `db`, `backend` e `frontend` e um volume nomeado para persistência.

## 10.2. Fluxo de cadastro

1. Usuário abre o módulo “Paciente” na interface.
2. O frontend consulta `GET /api/meta` para saber atributos, tipos e chaves.
3. Formulário produz um objeto JSON para `POST /api/paciente`.
4. A API verifica tipos e formato básico de campos antes de inserir; SQLAlchemy emite SQL.
5. PostgreSQL valida PK, FK, UNIQUE, CHECK e triggers aplicáveis.
6. A API retorna um registro criado (201) ou erro apropriado (por exemplo 409/422); a interface exibe mensagem.

**Não confundir a validação da API com a do banco:** a API facilita o uso e devolve erros claros, mas regras estruturais devem existir também no SGBD quando forem invariantes de integridade.

## 10.3. Endpoints úteis

| Método e rota | Resultado |
|---|---|
| `GET /health` | JSON de saúde; verifica acesso ao banco |
| `GET /docs` | Swagger UI gerado pelo FastAPI |
| `GET /openapi.json` | Especificação OpenAPI |
| `GET /api/meta` | Metadados das 20 tabelas |
| `GET /api/stats` | Contagem de linhas por tabela |
| `GET /api/{recurso}` | Listagem com `limit`, `offset` e filtro por coluna |
| `GET /api/{recurso}/{chave}` | Registro por PK |
| `POST /api/{recurso}` | Inclusão |
| `PUT/PATCH /api/{recurso}/{chave}` | Alteração |
| `DELETE /api/{recurso}/{chave}` | Exclusão sujeita a restrições |
| `GET /api/prontuario/{cpf}` | Paciente com conjuntos relacionados e idade derivada |
| `GET /api/relatorios/medicoes-fora-faixa` | Medições fora de referência |
| `GET /api/relatorios/tratamentos-ativos` | Episódios ativos |
| `GET /api/relatorios/agendamentos-pendentes` | Agendas pendentes |
| `GET /api/relatorios/consultas-por-estabelecimento` | Agregação de consultas por local |

**Chave composta na URL:** usa componentes separados por vírgula, por exemplo `GET /api/paciente_condicao/00000000001,1,2026-11-01`. O ID e a data do exemplo são ilustrativos: só funcionarão se o registro existir. CPFs do seed são sintéticos.

## 10.4. Códigos HTTP

`200`: operação de leitura/alteração com sucesso. `201`: criação realizada. `204`: exclusão bem-sucedida sem corpo. `404`: recurso ou registro não encontrado. `409`: conflito de chave única ou referência. `422`: dado/formato inválido ou CHECK violado. Uma falha interna inesperada pode provocar `500`, mas isso não significa que qualquer erro de regra seja 500.

## 10.5. `/health` não é uma tela

O endpoint retorna JSON como `{"status": "ok", "database": "postgresql"}`. No frontend há indicador de saúde, mas ele não substitui o teste do endpoint. Se o frontend não iniciou por depender de `backend: service_healthy`, o navegador poderá mostrar erro de conexão em vez de JSON.

## 10.6. Limites de segurança

Este programa é uma entrega acadêmica com dados fictícios. **Não há autenticação/autorização por usuário ou auditoria clínica de produção.** O Compose restringe a porta do Nginx ao `127.0.0.1` do computador, mas essa medida não substitui controles de acesso. Não publicar uma instância aberta nem alimentar com dados reais de pacientes.


# 11. Fedora: do ambiente preparado à apresentação

Todas as instruções abaixo partem da pasta do projeto. Use aspas no caminho porque `Projeto Final` contém espaço.

## 11.1. Entrar no projeto

```bash
cd "/home/thiago_jj/BD/Projeto Final/Grupo3_Farmacoterapia_Completo"
```

## 11.2. Preparação prévia (pode baixar imagens, mas não sobe serviços)

```bash
bash scripts/SUPER_MEGA_FEDORA.sh preparar
```

O script confere Docker/Compose, cria `.env` com senha aleatória se inexistente, prepara a suíte local, valida a entrega, constrói o backend e baixa imagens do PostgreSQL/Nginx. **Não é o comando adequado para rodar de surpresa em sala sem internet.** Faça isso antes.

## 11.3. No dia: iniciar e validar

```bash
bash scripts/SUPER_MEGA_FEDORA.sh apresentar
```

O projeto sobe o banco, verifica saúde, sobe a API, espera o backend ficar saudável, inicia o frontend, roda a carga de demonstração se a base ainda não tiver pacientes, aplica o verificador PostgreSQL e executa as consultas oficiais. Os logs são salvos em `evidencias/`.

Se você ainda não preparou nada, `bash scripts/SUPER_MEGA_FEDORA.sh tudo` faz preparação + apresentação (mais demorado e possivelmente requer internet).

## 11.4. Conferir serviços e saúde

```bash
docker compose ps -a
curl -i http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/api/stats | python3 -m json.tool
```

A porta real é `APP_PORT` no `.env`, que por padrão é `8080`. Se você configurou outra porta, substitua.

## 11.5. Abrir a interface e o Swagger

```bash
xdg-open http://127.0.0.1:8080
xdg-open http://127.0.0.1:8080/docs
```

## 11.6. Entrar no PostgreSQL e inspecionar relações

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

No console `psql`:

```sql
\dt
\d paciente
\d atendimento
\d medicao_clinica
SELECT cpf, nome_completo FROM paciente;
SELECT COUNT(*) FROM paciente;
\q
```

## 11.7. Executar as oito consultas oficiais

**No terminal Fedora, fora do psql:**

```bash
docker compose exec -T db sh -c   'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'   < backend/sql/03_consultas_academicas.sql
```

O `-T` desativa pseudo-TTY, necessário para redirecionar o arquivo SQL pelo `<`. O `-X` ignora configurações do usuário no psql; `ON_ERROR_STOP=1` para no primeiro erro SQL. Isso torna a demonstração mais previsível.

## 11.8. Testar somente o código Python (sem iniciar serviços)

```bash
bash scripts/TESTAR_CODIGO_FEDORA.sh
```

O script usa `python -m pytest -q` dentro de `backend`, com SQLite auxiliar. Os resultados não são equivalentes a testes dos triggers no PostgreSQL.

## 11.9. Testar triggers no PostgreSQL

```bash
docker compose exec -T backend python -m app.check_postgres
```

É necessário que os serviços estejam saudáveis. O script usa transações revertidas para validar restrições sem manter registros de teste.

## 11.10. Encerrar sem perder os dados

```bash
docker compose down
```

**Nunca use `docker compose down -v` para uma parada normal**, porque a opção `-v` remove o volume de dados. O arquivo `.env` possui senha local e não deve ser enviado em ZIP público.


# 12. Diagnóstico de falhas — respostas prontas

| Sintoma | Causa provável / o que testar |
|---|---|
| `docker: command not found` | Docker não está instalado no Fedora. Verifique instalação oficial e plugin Compose. |
| `permission denied` no socket Docker | Usuário sem permissão para conectar ao daemon; conferir `docker info` e política de acesso. |
| `port is already allocated` | Outra aplicação ocupa a porta de Nginx; altere `APP_PORT` no `.env` (antes de reapresentar). |
| `backend unhealthy` | API não concluiu startup; ver `docker compose logs --tail=150 backend`. |
| `psycopg: incomplete placeholder '%'` | Versão antiga de `backend/app/db.py`: o PL/pgSQL foi enviado pelo driver sem tratamento do `%`. Na versão corrigida deve existir `conn.execute(text(executable))`. |
| Navegador não abre `/health` | Conferir `docker compose ps -a`, `curl -i`, o estado de Nginx e a porta. `/health` responde JSON. |
| `502 Bad Gateway` | Nginx está no ar, mas não alcança backend; verificar saúde/rede/logs. |
| `404 Not Found` em API | Verificar rota/recurso/chave; nem todas as oito SQL têm endpoint próprio. |
| `409 Conflict` | FK inexistente, chave duplicada ou exclusão referenciada; verificar os valores e vínculos. |
| `422 Unprocessable Entity` | Dados incompletos, CPF fora do formato ou CHECK violado. |
| Consulta retorna zero linhas | O banco pode estar vazio ou o filtro não combinar com os dados; conferir seed e parâmetros. |
| Dados do seed não aparecem | `seed_demo.py` não insere nada quando já existe pelo menos um paciente; verificar `SELECT COUNT(*) FROM paciente;`. |
| `psycopg-binary==3.2.7 not found` no host | Dependência local desatualizada/indisponível; para testes SQLite usar `requirements-dev-local.txt`. O Docker instala deps de produção em sua própria imagem. |
| `ModuleNotFoundError: app` com pytest | Executar `(cd backend && .venv/bin/python -m pytest -q)` em vez de `pytest` genérico. |
| Diagramas não coincidem com os originais | Os XMLs do ZIP anterior são reconstruções; compare com os PDFs/slides e arquivos autênticos, se disponíveis. |

### Comando de diagnóstico sem apagar o banco

```bash
cd "/home/thiago_jj/BD/Projeto Final/Grupo3_Farmacoterapia_Completo"
bash scripts/SUPER_MEGA_FEDORA.sh diagnosticar
```

### Logs úteis

```bash
docker compose ps -a
docker compose logs --no-color --tail=100 db
docker compose logs --no-color --tail=150 backend
docker compose logs --no-color --tail=80 frontend
```

**Não altere as credenciais do `.env` depois da criação do volume PostgreSQL como solução automática de emergência.** Variáveis de ambiente de inicialização do contêiner não redefinem magicamente as credenciais já gravadas no volume existente.


# 13. Evidências, testes e o que cada um prova

## 13.1. Três camadas de verificação

**Estática (sem PostgreSQL):** inspeção e validação da existência de 20 relações, das PKs e FKs, de arquivos obrigatórios, dos diagramas reconstruídos e de sintaxe. Não simula regras do SGBD.

**Testes locais Python/SQLite:** exercitam endpoints, regras da API, operações CRUD e consultas com base auxiliar. Execute `python -m pytest -q` a partir de `backend`. Para as funções PL/pgSQL, execute os testes do PostgreSQL.

**Teste de integração PostgreSQL/Docker:** realizado pela rotina `python -m app.check_postgres` e pelos scripts de apresentação, quando executados em máquina com Docker. É o teste que demonstra a execução real das triggers e a arquitetura dos três serviços. Esse teste **não foi executado neste ambiente de preparação**, portanto não deve ser descrito como concluído sem as evidências do Fedora.

## 13.2. O que coletar para o professor

- Captura do painel com dados fictícios e indicador de API saudável.
- `docker compose ps -a` com três serviços ativos.
- JSON de `/health` mostrando PostgreSQL.
- `\dt` com o conjunto de relações.
- Trecho de `\d atendimento` exibindo o CHECK de executor.
- Trecho de `\d medicao_clinica` exibindo as FKs compostas.
- Saída das oito consultas SQL.
- Saída do teste de integridade do PostgreSQL.
- Resultado de `pytest` local.

O script de execução já grava vários logs em `evidencias/`; não inclua `.env`, credenciais nem dados de pacientes reais na entrega.

## 13.3. Não confundir três tipos de sucesso

Uma API pode responder `/health` enquanto uma consulta específica é incorreta. Um teste SQLite pode passar enquanto a função PL/pgSQL falha. Um diagrama XML pode ser parseável enquanto seu layout conceitual não corresponde ao desenho original. **Apresente evidências correspondentes à afirmação feita**.


# 14. Roteiro de apresentação com tempo e transições

O PDF da apresentação possui 18 páginas, mas páginas 16 e 17 repetem o slide de demonstração com notas repartidas. O roteiro oral proposto totaliza aproximadamente **20 minutos**, com maior ênfase no EER, mapeamento e demonstração.

| Parte | Tempo sugerido | O que dizer/mostrar |
|---|---:|---|
| Introdução, objetivo e agenda | 2 min | Minimundo e quatro entregas |
| EER e notação | 5 min | Paciente, compostos, fraca, especialização, associativas |
| Mapeamento e integridade | 4 min | PKs, FKs, CHECK, triggers, exemplos de medição/condição |
| Sistema e decisões | 3 min | Arquitetura, oito SQL, porquês e limites |
| Demonstração em tela | 5 min | diagramas, painel, uma SQL e saúde |
| Conclusão | 1 min | síntese e perguntas |

**Ajuste conforme professor:** a própria apresentação reserva cerca de 6 minutos para mostrar EER e relacional no diagrams.net; se esse for o foco da avaliação, priorize os diagramas e reduza a navegação na interface.

## 14.1. Sequência de demonstração segura

1. Deixe o `docker compose ps -a` pronto, com serviços iniciados antes de falar.
2. Abra o EER e mostre `PACIENTE` no centro, os quatro blocos e a entidade fraca.
3. Mostre `Utiliza` e `Tem`, explicando por que podem haver episódios recorrentes.
4. Localize especialização `d` e participação total de `Contém` (com ressalva do banco).
5. Abra o relacional e localize PK composta de `PACIENTE_CONDICAO`.
6. No terminal PostgreSQL, mostre `\d medicao_clinica` e a integridade composta.
7. Execute Q5 (LEFT JOIN/COUNT) ou Q7 (supervisão); explique sem ler linha por linha de forma mecânica.
8. Mostre frontend e `/health`; feche com o motivo da modelagem.

**Frase de transição útil:** “A relação conceitual explica a regra. Agora vamos ver onde essa regra foi preservada no esquema: nesta PK, nesta FK, neste CHECK ou nesta trigger.”

## 14.2. Plano de contingência de cinco minutos

Se o professor limitar a apresentação, mostre: 45 segundos do minimundo, 75 segundos do EER, 60 segundos de mapeamento (contato, condição e medição), 60 segundos de SQL e frontend, 30 segundos de testes/limitações, 30 segundos de conclusão. Se Docker falhar, use os diagramas e resultados já salvos em `evidencias/`, **sem alegar que os serviços estão rodando**.


# 15. Perguntas de banca — respostas precisas

Treine respostas de 20 a 45 segundos. As perguntas abaixo são prováveis **por causa das estruturas do projeto**; não são perguntas fornecidas pelo professor.


**1. Por que usar EER em vez de desenhar tabelas diretamente?**

Porque primeiro representa entidades, relacionamentos, atributos compostos, especialização, entidade fraca e regras do domínio; só depois o algoritmo de mapeamento decide as relações físicas.


**2. O que diferencia EER de ER simples?**

A extensão permite expressar especializações/generalizações e estruturas como subclassificação, além da organização conceitual de entidades e relações.


**3. Por que PACIENTE está no centro?**

É o principal sujeito do histórico; numerosas ocorrências clínicas e administrativas referenciam seu CPF.


**4. Por que CPF é chave primária?**

Foi a decisão natural do grupo dado que o minimundo exige CPF. O esquema usa uma PK textual de 11 caracteres; não valida os dígitos verificadores.


**5. Um CPF pode aparecer em tabelas distintas?**

Sim. Paciente, profissional e estagiário têm suas próprias relações; a PK é única dentro de cada tabela, não globalmente entre todas.


**6. Qual é a diferença entre PK e FK?**

PK identifica univocamente uma linha. FK impõe referência a uma chave válida de outra tabela, conforme nulidade/regras definidas.


**7. Por que CONTATO_EMERGENCIA é fraca?**

Não possui identidade independente do paciente neste modelo; sua PK é o CPF do proprietário, também FK.


**8. A PK do contato obriga que todos tenham contato?**

Não. Garante no máximo um contato por paciente e impede contato órfão, mas não obriga a existência do contato para todo paciente.


**9. Por que USO_MEDICAMENTO tem id_uso?**

Porque o mesmo par paciente–medicamento pode aparecer repetidamente ao longo do tempo; cada episódio recebe identificação própria.


**10. Por que PACIENTE_CONDICAO usa PK composta de três campos?**

Porque CPF + condição apenas não diferencia recorrências; data_inicio distingue episódios de uma condição no mesmo paciente.


**11. Qual a diferença entre tipo de parâmetro e medição?**

Tipo define o que será aferido, unidade e referência; medição registra um valor e data/hora observados para paciente.


**12. Por que AGENDAMENTO_PARAMETRO é necessário?**

Porque entre agendamento e tipo de parâmetro há N:N, que exige uma tabela associativa no modelo relacional.


**13. O banco garante que todo agendamento tenha parâmetro?**

O EER exige participação total, mas o esquema físico atual não impõe integralmente esse mínimo: a ligação pode ser criada em transação posterior.


**14. Como medições avulsas são representadas?**

Por medicao_clinica.id_agendamento nulo; CPF e parâmetro continuam obrigatórios.


**15. Quais são as duas FKs compostas da medição?**

(id_agendamento,id_tipo_parametro) para agendamento_parametro e (id_agendamento,cpf_paciente) para agendamento_medicao.


**16. Por que a FK composta de paciente exige UNIQUE no agendamento?**

Porque a referência é ao par de colunas; o par precisa ser uma chave única da tabela alvo.


**17. Por que há mais setas que restrições FK?**

Porque duas FKs compostas usam duas colunas cada; o desenho pode contar uma seta por componente.


**18. Por que a especialização é disjunta?**

Porque os tipos específicos de médico, farmacêutico e enfermeiro foram modelados como mutuamente exclusivos no registro da superclasse.


**19. Por que é parcial?**

Porque outros conselhos são possíveis e o profissional pode permanecer só na superclasse.


**20. Como validar CRM/CRF/COREN?**

As triggers PL/pgSQL conferem se a inserção na subclasse é compatível com conselho_registro e impedem subclasses incompatíveis.


**21. Por que trigger em vez de CHECK para subclasse?**

CHECK de uma linha não é adequado para consultar outras tabelas; a trigger verifica a superclasse e outras subclasses.


**22. O CHECK de atendimento garante o quê?**

Executor profissional direto exclusivo OU estagiário com supervisor; evita combinações inválidas.


**23. Como consulta e atendimento aparecem no prontuário?**

O sistema recupera cada relação pelo CPF do paciente. O histórico de consultas inclui uma visão paginada com o profissional e o local.


**24. Por que idade não é coluna?**

É derivada da data de nascimento e do dia atual; armazená-la causaria desatualização.


**25. Qual a diferença entre INNER JOIN e LEFT JOIN?**

INNER exige correspondência dos dois lados; LEFT preserva a linha do lado esquerdo mesmo sem par.


**26. Por que COUNT(id_consulta) e não COUNT(*) na Q5?**

Com LEFT JOIN, COUNT(*) contaria linha do estabelecimento sem consulta; COUNT da PK de consulta retorna zero.


**27. O que é HAVING?**

Filtro aplicado aos grupos depois da agregação, diferente de WHERE que filtra linhas.


**28. Qual a função de CURRENT_DATE na Q3?**

Limitar tratamentos a episódios que já começaram e cujo término previsto ainda não passou.


**29. O que quer dizer NULL?**

Ausência de valor informado; não é igual a zero, string vazia ou falso. Compare com IS NULL.


**30. Por que Q4 pode produzir linhas repetindo agendamento?**

Porque um agendamento pode conter vários parâmetros; o JOIN gera uma linha para cada combinação correspondente.


**31. Q8 conta medicamentos diferentes?**

Não, conta episódios de uso (`id_uso`), inclusive usos repetidos do mesmo medicamento.


**32. O que faz SQLAlchemy?**

Descreve o esquema e gera operações SQL por Core no backend; não substitui o PostgreSQL.


**33. O que é FastAPI?**

Framework Python que define endpoints HTTP e documentação OpenAPI do sistema.


**34. O que faz Nginx?**

Entrega os arquivos web e atua como proxy entre navegador e API FastAPI.


**35. Por que Docker Compose?**

Define e coordena db, backend e frontend, suas redes, dependências, healthchecks e volume de dados.


**36. O que o /health comprova?**

A API está respondendo e consegue consultar o banco; não comprova sozinho todas as regras e consultas.


**37. Qual a diferença entre status 409 e 422?**

409 geralmente representa conflitos de unicidade/referência; 422 indica dados ou restrições de validação rejeitados.


**38. Por que os testes SQLite não bastam?**

SQLite não executa as funções/trigger PL/pgSQL; é preciso integrar com PostgreSQL para confirmar comportamento real.


**39. O que foi o erro do caractere %?**

O driver psycopg interpretava o `%` de RAISE EXCEPTION como marcador; a versão corrigida envia SQL compilado via text().


**40. Por que não apagar o volume ao finalizar?**

O volume guarda dados persistentes; `docker compose down` para contêineres, enquanto `down -v` remove também volumes nomeados.


**41. Que dados podem entrar no sistema de apresentação?**

Apenas dados inteiramente fictícios; não há controles para processamento clínico real nem autorização por perfil.


**42. Qual o risco de tratar o diagrama reconstruído como original?**

O layout e cardinalidades secundárias podem ter sido inferidos. O material declara a reconstrução e exige comparação com os artefatos genuínos.


**43. Como responder se o professor apontar uma limitação?**

Descreva o domínio, o mecanismo existente, a lacuna concreta e uma possível evolução, sem afirmar implementação que não existe.


**44. Como demonstrar uma FK no terminal?**

Usar `\d nome_tabela` no psql e apontar as colunas/constraint exibidas; para comportamentos, executar teste controlado com rollback.


**45. O script seed pode duplicar dados?**

Ele retorna sem inserir quando a tabela paciente já contém registros; isso evita duplicação simples, mas também pode deixar uma base parcialmente populada sem recuperação automática.


**46. Como o frontend monta os formulários?**

Busca `/api/meta`, que expõe campos, tipos, obrigatoriedade, PK e FKs; app.js usa essas informações para montar controles.


**47. Por que uma relação pode ter duas FKs para a mesma tabela?**

Papéis distintos: atendimento aponta para profissional realizador e profissional supervisor; semanticamente são relacionamentos diferentes.


**48. O que é integridade referencial?**

Regra de que referências FK devem apontar a linhas válidas ou ser NULL quando permitido, respeitando ação de exclusão.


**49. A falta de registros na Q1 significa falha?**

Não necessariamente. O CPF filtrado pode não existir, o seed pode não ter sido executado, ou o banco pode ter sido previamente populado.


**50. O que realmente prova a sequência de apresentação?**

O modelo e os arquivos mostram desenho; tests mostram casos exercitados; PostgreSQL+Compose ao vivo mostram aplicação integrada.


# 16. Exercícios para estudo em grupo

Faça primeiro sem consultar as respostas. As questões 1–10 tratam dos arquivos do projeto; as questões 11–18 são aplicações do conteúdo de Banco de Dados.

1. Nomeie as três entidades com CPF como PK e as três tabelas da especialização por conselho.
2. Explique por que `contato_emergencia` usa `cpf_paciente` tanto como PK quanto FK e o que isso impede.
3. Diga qual tripla constitui a PK de `paciente_condicao` e dê um exemplo de recorrência permitida.
4. Diferencie uma medição avulsa de uma medição agendada usando `id_agendamento`.
5. Descreva os dois padrões aceitos no CHECK do executor do atendimento.
6. Por que uma FK simples `medicao_clinica.id_agendamento` seria insuficiente?
7. Localize uma regra do EER que ainda não está totalmente garantida no banco.
8. Por que o cálculo da idade deve ser feito a partir de `data_nascimento`?
9. Quais rotas você abriria para verificar servidor, estatísticas e prontuário?
10. Diga como executar as Q1–Q8 com `ON_ERROR_STOP=1` no terminal Fedora.
11. Escreva um SELECT de pacientes sem consulta usando `NOT EXISTS`.
12. Escreva uma consulta com `LEFT JOIN` que conte pacientes por número de consultas, incluindo zero.
13. Como contar condições **distintas** sem confundir com episódios?
14. Explique o resultado de `COUNT(*)` e `COUNT(c.id_consulta)` quando há um estabelecimento sem consultas após LEFT JOIN.
15. Explique a diferença entre `WHERE COUNT(*) > 1` e `HAVING COUNT(*) > 1`.
16. Qual comando psql apresenta chaves/constraints da tabela `atendimento`?
17. Como usar uma transação para experimentar inserções e desfazer tudo ao final?
18. Quais três evidências separam validação estática, teste SQLite e teste PostgreSQL?

## Gabarito comentado

1. `paciente`, `profissional_saude`, `estagiario`. Subclasses: `medico`, `farmaceutico`, `enfermeiro`, cuja PK é também FK `cpf_profissional`.
2. O contato depende do paciente e seu CPF é identificador suficiente; sem paciente a FK falha, e um segundo contato para o mesmo CPF viola PK. Não obriga todo paciente a ter contato.
3. `(cpf_paciente, id_condicao, data_inicio)`. Mesmo CPF e mesma condição em duas datas distintas gera dois registros válidos.
4. Avulsa: `id_agendamento IS NULL`. Agendada: não nulo e conforme FKs compostas de CPF/parâmetro.
5. Profissional realizador sem estagiário/supervisor **ou** estagiário e supervisor sem profissional realizador.
6. A FK simples asseguraria apenas a existência do agendamento, não o CPF correto nem parâmetro efetivamente previsto.
7. Participação total de agendamento em `Contém`: a tabela associativa não torna obrigatória a presença de ao menos uma linha após a inserção de agenda.
8. Idade varia com o tempo; salvar apenas data de nascimento evita anomalia de atualização.
9. `/health`, `/api/stats` e `/api/prontuario/{cpf}`, respectivamente; `/docs` mostra Swagger.
10. Use `docker compose exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < backend/sql/03_consultas_academicas.sql` na raiz do projeto.
11. `SELECT p.cpf FROM paciente p WHERE NOT EXISTS (SELECT 1 FROM consulta c WHERE c.cpf_paciente=p.cpf);`.
12. `SELECT p.cpf, COUNT(c.id_consulta) FROM paciente p LEFT JOIN consulta c ON c.cpf_paciente=p.cpf GROUP BY p.cpf;`.
13. `COUNT(DISTINCT pc.id_condicao)`, e não `COUNT(*)`, porque episódios podem repetir a mesma condição.
14. `COUNT(*)=1` pela linha preservada; `COUNT(c.id_consulta)=0`, pois a coluna da tabela à direita fica NULL.
15. `WHERE COUNT(*) > 1` é inválido no contexto usual de agregação; use `HAVING COUNT(*) > 1` após `GROUP BY`.
16. Dentro do psql: `\d atendimento` (ou `\d+ atendimento`).
17. `BEGIN;` seguido de operações de teste e `ROLLBACK;`. Garanta apenas dados fictícios e ações transacionais.
18. Validador das tabelas/arquivos; `python -m pytest -q` em SQLite; `python -m app.check_postgres` e serviço `/health` com PostgreSQL real.


# 17. Revisão final e cartão de bolso

## 17.1. Checklist antes de apresentar

- [ ] Docker e `docker compose` acessíveis no Fedora.
- [ ] `.env` criado, senha não compartilhada e porta conferida.
- [ ] Executado previamente `SUPER_MEGA_FEDORA.sh preparar` com acesso à internet.
- [ ] Executado `SUPER_MEGA_FEDORA.sh apresentar` e serviços saudáveis.
- [ ] JSON `/health` indica `postgresql` e frontend abre.
- [ ] `python -m app.check_postgres` concluiu sem erro na máquina de apresentação.
- [ ] Q1–Q8 rodaram no PostgreSQL real e saídas foram salvas.
- [ ] EER e relacional abertos com zoom adequado e legenda conhecida.
- [ ] Diagramas reconstruídos conferidos contra os arquivos autênticos, se disponíveis.
- [ ] Equipe sabe explicar PK composta, FKs compostas, CHECK e triggers.
- [ ] Apenas CPFs e dados fictícios serão exibidos.

## 17.2. O que memorizar sem olhar

**Mapa:** paciente no centro; profissionais/estagiários; consultas/atendimentos; agendas/parâmetros/medições; medicamentos/usos; condições/episódios; alergias/exames. **Números:** 20 relações, 28 restrições de FK e oito consultas SQL. **Três exemplos fundamentais:** contato com PK=FK; condição com PK tripla; medição com duas FKs compostas. **Duas restrições especiais:** CHECK de executor e gatilhos de conselho e subclasses. **Uma limitação reconhecida:** participação total de agendamento em `Contém` não totalmente imposta no esquema físico.

## 17.3. Resumo oral de 60 segundos

“O projeto representa o acompanhamento farmacoterapêutico por meio de um EER em Chen, transformado em 20 relações PostgreSQL. Usamos CPF como chave das pessoas, PK composta para registrar episódios de condição de saúde, entidade fraca para contato de emergência e especialização disjunta/parcial para profissionais. O banco usa FKs e CHECKs para garantir integridade, inclusive duas FKs compostas que mantêm CPF e parâmetro coerentes com o agendamento, além de triggers para regras entre tabelas. Uma API FastAPI com SQLAlchemy atende uma interface HTML/CSS/JavaScript servida pelo Nginx. A etapa final inclui oito consultas SQL e execução com Docker Compose, demonstradas com dados fictícios. Sabemos também distinguir o que está desenhado no EER do que o banco realmente garante.”

## 17.4. Plano de estudos do grupo

**Sessão 1 — 45 min:** cada integrante explica uma entidade, seu identificador e pelo menos uma FK; depois compara com o EER. **Sessão 2 — 45 min:** cada um interpreta duas consultas SQL, identificando JOIN, WHERE, GROUP BY e efeito de NULL. **Sessão 3 — 45 min:** execução real no Fedora, diagnóstico de falhas e gravação de evidências. **Sessão 4 — 30 min:** simulação de banca: 10 perguntas aleatórias do capítulo 15; ninguém consulta o documento antes de responder.

---

# 18. Apêndice técnico: esquema físico completo

O catálogo seguinte lista, diretamente do SQLAlchemy, os **20 nomes de tabela, suas PKs, FKs e colunas** com tipo, nulidade e referências. Ele serve para consulta do grupo e para montar o roteiro de explicação no `psql`. Para regras completas (CHECK, UNIQUE, triggers), consulte os arquivos SQL e `schema.py`.


## agendamento_medicao

**Papel:** Agenda de parâmetros clínicos para paciente.

**Chave primária:** `id_agendamento`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`; `(cpf_profissional) → profissional_saude(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_agendamento` | `INTEGER` | não | sim |
| `data_prevista` | `DATE` | não | não |
| `horario_previsto` | `VARCHAR(5)` | não | não |
| `status` | `VARCHAR(20)` | não | não |
| `observacoes_orientacoes` | `TEXT` | sim | não |
| `cpf_paciente` | `VARCHAR(11)` | não | não |
| `cpf_profissional` | `VARCHAR(11)` | não | não |

**Outras restrições nomeadas:** `ck_agendamento_status`, `uq_agendamento_paciente`, `ck_horario_formato`.


## agendamento_parametro

**Papel:** Associação N:N de agenda e parâmetro.

**Chave primária:** `id_agendamento`, `id_tipo_parametro`.

**Referências FK:** `(id_agendamento) → agendamento_medicao(id_agendamento)`; `(id_tipo_parametro) → tipo_parametro(id_tipo_parametro)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_agendamento` | `INTEGER` | não | sim |
| `id_tipo_parametro` | `INTEGER` | não | sim |


## atendimento

**Papel:** Registro de execução ou supervisão.

**Chave primária:** `id_atendimento`.

**Referências FK:** `(cpf_estagiario) → estagiario(cpf)`; `(cpf_paciente) → paciente(cpf)`; `(cpf_profissional_realiza) → profissional_saude(cpf)`; `(cpf_profissional_supervisiona) → profissional_saude(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_atendimento` | `INTEGER` | não | sim |
| `data_atendimento` | `DATETIME` | não | não |
| `observacoes` | `TEXT` | sim | não |
| `cpf_paciente` | `VARCHAR(11)` | não | não |
| `cpf_profissional_realiza` | `VARCHAR(11)` | sim | não |
| `cpf_profissional_supervisiona` | `VARCHAR(11)` | sim | não |
| `cpf_estagiario` | `VARCHAR(11)` | sim | não |

**Outras restrições nomeadas:** `ck_atendimento_executor`.


## condicao_saude

**Papel:** Catálogo de condições clínicas.

**Chave primária:** `id_condicao`.

**Referências FK:** não há.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_condicao` | `INTEGER` | não | sim |
| `nome_condicao` | `VARCHAR(180)` | não | não |
| `tipo_condicao` | `VARCHAR(20)` | não | não |

**Outras restrições nomeadas:** `ck_condicao_tipo`, UniqueConstraint.


## consulta

**Papel:** Consulta vinculada a paciente, profissional e local.

**Chave primária:** `id_consulta`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`; `(cpf_profissional) → profissional_saude(cpf)`; `(id_estabelecimento) → estabelecimento_saude(id_estabelecimento)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_consulta` | `INTEGER` | não | sim |
| `data_realizacao` | `DATETIME` | não | não |
| `especialidade_medica` | `VARCHAR(150)` | sim | não |
| `cpf_paciente` | `VARCHAR(11)` | não | não |
| `cpf_profissional` | `VARCHAR(11)` | não | não |
| `id_estabelecimento` | `INTEGER` | não | não |


## contato_emergencia

**Papel:** Contato dependente do paciente.

**Chave primária:** `cpf_paciente`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `cpf_paciente` | `VARCHAR(11)` | não | sim |
| `nome` | `VARCHAR(180)` | não | não |
| `numero_telefone` | `VARCHAR(30)` | não | não |
| `relacao_paciente` | `VARCHAR(70)` | não | não |


## enfermeiro

**Papel:** Subclasse de profissional (COREN).

**Chave primária:** `cpf_profissional`.

**Referências FK:** `(cpf_profissional) → profissional_saude(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `cpf_profissional` | `VARCHAR(11)` | não | sim |


## estabelecimento_saude

**Papel:** Locais de atendimento.

**Chave primária:** `id_estabelecimento`.

**Referências FK:** não há.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_estabelecimento` | `INTEGER` | não | sim |
| `nome_estabelecimento` | `VARCHAR(200)` | não | não |
| `logradouro` | `VARCHAR(180)` | sim | não |
| `numero_endereco` | `VARCHAR(20)` | sim | não |
| `complemento` | `VARCHAR(120)` | sim | não |
| `bairro` | `VARCHAR(100)` | sim | não |
| `cidade` | `VARCHAR(100)` | sim | não |
| `estado` | `VARCHAR(2)` | sim | não |
| `cep` | `VARCHAR(8)` | sim | não |
| `tipo_estabelecimento` | `VARCHAR(90)` | sim | não |
| `tipo_atendimento` | `VARCHAR(20)` | não | não |

**Outras restrições nomeadas:** `ck_estabelecimento_tipo`.


## estagiario

**Papel:** Pessoa em formação que pode executar atendimento.

**Chave primária:** `cpf`.

**Referências FK:** não há.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `nome_completo` | `VARCHAR(180)` | não | não |
| `cpf` | `VARCHAR(11)` | não | sim |
| `telefone` | `VARCHAR(30)` | sim | não |
| `instituicao_ensino` | `VARCHAR(200)` | não | não |
| `curso_formacao` | `VARCHAR(150)` | não | não |

**Outras restrições nomeadas:** `ck_estagiario_cpf_tamanho`.


## farmaceutico

**Papel:** Subclasse de profissional (CRF).

**Chave primária:** `cpf_profissional`.

**Referências FK:** `(cpf_profissional) → profissional_saude(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `cpf_profissional` | `VARCHAR(11)` | não | sim |


## medicamento

**Papel:** Catálogo de medicamentos.

**Chave primária:** `id_medicamento`.

**Referências FK:** não há.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_medicamento` | `INTEGER` | não | sim |
| `nome_medicamento` | `VARCHAR(180)` | não | não |

**Outras restrições nomeadas:** UniqueConstraint.


## medicao_clinica

**Papel:** Medição observada; opcionalmente agendada.

**Chave primária:** `id_medicao`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`; `(id_agendamento, cpf_paciente) → agendamento_medicao(id_agendamento, cpf_paciente)`; `(id_agendamento, id_tipo_parametro) → agendamento_parametro(id_agendamento, id_tipo_parametro)`; `(id_tipo_parametro) → tipo_parametro(id_tipo_parametro)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_medicao` | `INTEGER` | não | sim |
| `valor` | `NUMERIC(14, 3)` | não | não |
| `data_hora` | `DATETIME` | não | não |
| `cpf_paciente` | `VARCHAR(11)` | não | não |
| `id_tipo_parametro` | `INTEGER` | não | não |
| `id_agendamento` | `INTEGER` | sim | não |


## medico

**Papel:** Subclasse de profissional (CRM).

**Chave primária:** `cpf_profissional`.

**Referências FK:** `(cpf_profissional) → profissional_saude(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `cpf_profissional` | `VARCHAR(11)` | não | sim |


## paciente

**Papel:** Cadastro e dados sociodemográficos.

**Chave primária:** `cpf`.

**Referências FK:** não há.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `nome_completo` | `VARCHAR(180)` | não | não |
| `data_nascimento` | `DATE` | não | não |
| `sexo_biologico` | `VARCHAR(35)` | sim | não |
| `genero` | `VARCHAR(60)` | sim | não |
| `cpf` | `VARCHAR(11)` | não | sim |
| `rg` | `VARCHAR(25)` | sim | não |
| `numero_cns` | `VARCHAR(15)` | sim | não |
| `telefone` | `VARCHAR(30)` | sim | não |
| `email` | `VARCHAR(150)` | sim | não |
| `logradouro` | `VARCHAR(180)` | sim | não |
| `numero_endereco` | `VARCHAR(20)` | sim | não |
| `complemento` | `VARCHAR(120)` | sim | não |
| `bairro` | `VARCHAR(100)` | sim | não |
| `cidade` | `VARCHAR(100)` | sim | não |
| `estado` | `VARCHAR(2)` | sim | não |
| `cep` | `VARCHAR(8)` | sim | não |
| `raca_cor` | `VARCHAR(20)` | sim | não |
| `estado_civil` | `VARCHAR(25)` | sim | não |
| `escolaridade` | `VARCHAR(100)` | sim | não |
| `ocupacao` | `VARCHAR(120)` | sim | não |
| `faixa_renda_familiar` | `VARCHAR(80)` | sim | não |
| `possui_plano_saude` | `BOOLEAN` | não | não |
| `operadora_plano_saude` | `VARCHAR(140)` | sim | não |

**Outras restrições nomeadas:** `ck_paciente_cns_tamanho`, `ck_plano`, UniqueConstraint, `ck_paciente_cpf_tamanho`, `ck_paciente_raca`, `ck_paciente_civil`.


## paciente_condicao

**Papel:** Episódios de condição por paciente.

**Chave primária:** `cpf_paciente`, `id_condicao`, `data_inicio`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`; `(id_condicao) → condicao_saude(id_condicao)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `cpf_paciente` | `VARCHAR(11)` | não | sim |
| `id_condicao` | `INTEGER` | não | sim |
| `data_inicio` | `DATE` | não | sim |


## profissional_saude

**Papel:** Superclasse de profissionais com conselho.

**Chave primária:** `cpf`.

**Referências FK:** não há.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `nome_completo` | `VARCHAR(180)` | não | não |
| `cpf` | `VARCHAR(11)` | não | sim |
| `telefone` | `VARCHAR(30)` | sim | não |
| `numero_registro` | `VARCHAR(40)` | não | não |
| `conselho_registro` | `VARCHAR(30)` | não | não |
| `especialidade_area_atuacao` | `VARCHAR(160)` | sim | não |
| `instituicao_vinculo_principal` | `VARCHAR(200)` | sim | não |

**Outras restrições nomeadas:** `uq_conselho_numero`, `ck_profissional_cpf_tamanho`.


## reacao_alergica

**Papel:** Reação associada a paciente e opcionalmente medicamento.

**Chave primária:** `id_reacao`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`; `(id_medicamento) → medicamento(id_medicamento)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_reacao` | `INTEGER` | não | sim |
| `descricao_reacao` | `TEXT` | não | não |
| `data_ocorrencia` | `DATE` | sim | não |
| `cpf_paciente` | `VARCHAR(11)` | não | não |
| `id_medicamento` | `INTEGER` | sim | não |


## resultado_exame

**Papel:** Resultado textual de exame por paciente.

**Chave primária:** `id_resultado`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_resultado` | `INTEGER` | não | sim |
| `nome_exame` | `VARCHAR(180)` | não | não |
| `resultado_textual` | `TEXT` | não | não |
| `cpf_paciente` | `VARCHAR(11)` | não | não |


## tipo_parametro

**Papel:** Catálogo de parâmetros e referências.

**Chave primária:** `id_tipo_parametro`.

**Referências FK:** `(cpf_profissional_cadastro) → profissional_saude(cpf)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_tipo_parametro` | `INTEGER` | não | sim |
| `nome_tipo` | `VARCHAR(150)` | não | não |
| `unidade_medida` | `VARCHAR(50)` | não | não |
| `valor_ref_min` | `NUMERIC(12, 3)` | sim | não |
| `valor_ref_max` | `NUMERIC(12, 3)` | sim | não |
| `descricao_referencia` | `TEXT` | sim | não |
| `cpf_profissional_cadastro` | `VARCHAR(11)` | sim | não |

**Outras restrições nomeadas:** UniqueConstraint, `ck_ref_intervalo`.


## uso_medicamento

**Papel:** Episódios de uso de medicamento.

**Chave primária:** `id_uso`.

**Referências FK:** `(cpf_paciente) → paciente(cpf)`; `(cpf_profissional) → profissional_saude(cpf)`; `(id_medicamento) → medicamento(id_medicamento)`.

| Coluna | Tipo SQLAlchemy | Nula? | PK? |
|---|---|---|---|
| `id_uso` | `INTEGER` | não | sim |
| `dose_prescrita` | `VARCHAR(110)` | não | não |
| `forma_farmaceutica` | `VARCHAR(110)` | não | não |
| `via_administracao` | `VARCHAR(100)` | não | não |
| `frequencia_uso` | `VARCHAR(130)` | não | não |
| `instrucoes_adicionais` | `TEXT` | sim | não |
| `prescrito_por_profissional` | `BOOLEAN` | não | não |
| `data_inicio` | `DATE` | não | não |
| `data_termino_prevista` | `DATE` | sim | não |
| `data_termino_efetiva` | `DATE` | sim | não |
| `cpf_paciente` | `VARCHAR(11)` | não | não |
| `id_medicamento` | `INTEGER` | não | não |
| `cpf_profissional` | `VARCHAR(11)` | sim | não |

**Outras restrições nomeadas:** `ck_prescricao`, `ck_termino_efetivo`, `ck_termino_previsto`.


# 19. Fontes, rastreabilidade e ressalvas

**Fontes internas consultadas:** `apresentacao/Acompanhamento_Farmacoterapeutico_Grupo3_APRESENTACAO.pdf` (slides e falas); relatórios PDF `ETAPA_1` até `ETAPA_4`; `docs/DECISOES_DE_MODELAGEM.md`; `docs/DICIONARIO_DADOS.md`; `backend/app/schema.py`; `backend/app/db.py`; `backend/app/main.py`; `backend/app/seed_demo.py`; `backend/app/check_postgres.py`; `backend/sql/01_schema_postgres.sql`, `02_integrity.sql` e `03_consultas_academicas.sql`; `docker-compose.yml`; scripts de execução e teste.

**Material teórico adicional:** explicações de PK/FK, cardinalidade, participação, normalização, JOIN, SQL, REST, transação e integridade são explicações didáticas aplicadas ao projeto; não representam trechos literais do minimundo.

**Diagramas:** os XMLs editáveis da versão corrigida são reconstruídos. O relatório e a apresentação original continuam no pacote. Se os XMLs originais do grupo estiverem disponíveis, **substitua as reconstruções por eles depois de conferir a correspondência semântica**. Um validador que conta formas/chaves não atesta fidelidade visual ou conceitual total.

**Execução:** os testes locais passaram em ambiente Python/SQLite; PostgreSQL/Docker e experiência gráfica dependem da execução no Fedora. O projeto é acadêmico e **não pode ser apresentado como sistema clínico seguro para uso real**.

**Nota de integridade:** CPFs, nomes, fármacos e dados clínicos da demonstração são inteiramente fictícios. Referências numéricas às faixas clínicas no seed destinam-se a testar SQL, não a orientar decisões médicas.

