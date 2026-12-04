# Roteiro de apresentação — 8 integrantes

**Projeto:** Sistema de Acompanhamento Farmacoterapêutico — Grupo 3  
**Duração sugerida:** 18 a 20 minutos  
**Objetivo:** explicar o minimundo, apresentar os diagramas EER e relacional, demonstrar o sistema em funcionamento e comprovar consultas e integridade no PostgreSQL.

> Substituam “Integrante 1” a “Integrante 8” pelos nomes reais. A divisão é por assunto; cada participante deve dominar principalmente a própria parte e conhecer a regra central do projeto.

## Divisão e tempo

| Integrante | Tempo | Parte | Material |
|---|---:|---|---|
| 1 | 1min45s | Problema, minimundo e objetivo | Abertura |
| 2 | 2min15s | Modelo EER e notação de Chen | Diagrama EER |
| 3 | 2min30s | Relacionamentos e decisões especiais do EER | Diagrama EER |
| 4 | 2min30s | Mapeamento relacional, tabelas e chaves | Diagrama relacional |
| 5 | 2min30s | Integridade e independência de consulta/atendimento | Diagrama + PostgreSQL |
| 6 | 2min | Arquitetura e backend | Swagger |
| 7 | 3min | Demonstração da interface | Sistema no navegador |
| 8 | 2min30s | Consultas SQL e conclusão | Terminal + PostgreSQL |

---

## Integrante 1 — Contexto e objetivo

**Fala sugerida**

“Nosso projeto é um Sistema de Acompanhamento Farmacoterapêutico. O problema que buscamos organizar é o registro das informações relacionadas ao paciente e ao seu acompanhamento ao longo do tempo: profissionais de saúde, consultas, atendimentos, medicamentos utilizados, condições de saúde, reações alérgicas, exames, agendamentos e medições clínicas.

A proposta não é apenas armazenar cadastros isolados. O banco precisa manter os vínculos entre essas informações e garantir que os registros respeitem as regras do domínio. Por isso, o trabalho foi desenvolvido em etapas: primeiro o modelo conceitual EER, depois o mapeamento relacional, em seguida a implementação do banco e da API, e por fim a interface e as consultas SQL.

Ao final, vamos mostrar os diagramas e executar o sistema para demonstrar que o modelo não ficou apenas na documentação: ele foi implementado e pode ser consultado.”

**Transição:** “Começando pela representação conceitual, o Integrante 2 vai explicar como o minimundo foi organizado no EER.”

## Integrante 2 — EER e notação de Chen

**Ação:** abrir `diagramas/EER_FINAL.drawio.xml` no diagrams.net. Começar pela entidade PACIENTE e percorrer as entidades centrais.

**Fala sugerida**

“No EER, usamos a notação de Chen. Os retângulos representam entidades, os losangos representam relacionamentos e as elipses representam atributos. Os atributos sublinhados identificam as chaves. Quando o atributo é derivado, ele aparece com elipse tracejada.

O paciente é uma entidade central do sistema porque vários registros do acompanhamento se relacionam a ele. Também temos entidades como PROFISSIONAL_SAUDE, ESTAGIARIO, MEDICAMENTO, CONSULTA, ATENDIMENTO, ESTABELECIMENTO_SAUDE, AGENDAMENTO_MEDICAO, TIPO_PARAMETRO e MEDICAO_CLINICA.

A idade, por exemplo, não é armazenada como um dado independente. Ela é calculada a partir da data de nascimento. Isso evita que o banco mantenha uma idade desatualizada com o passar do tempo.

Para PACIENTE, PROFISSIONAL_SAUDE e ESTAGIARIO, o CPF foi definido como chave primária. A escolha evita criar um identificador artificial para pessoas que já possuem um identificador natural definido no modelo.”

**Transição:** “Além das entidades, o EER precisa representar as regras e os relacionamentos entre elas. Essa parte será detalhada pelo Integrante 3.”

## Integrante 3 — Relacionamentos e decisões do EER

**Ação:** mostrar CONTATO_EMERGENCIA, a especialização de PROFISSIONAL_SAUDE, os relacionamentos Tem e Utiliza e a área de CONSULTA/ATENDIMENTO.

**Fala sugerida**

“Algumas decisões do EER merecem destaque. A primeira é CONTATO_EMERGENCIA: ela foi modelada como entidade fraca, identificada a partir do paciente. Isso representa a regra de que o contato de emergência depende de um paciente e, nesta modelagem, existe no máximo um contato desse tipo para cada paciente.

Também temos a especialização de PROFISSIONAL_SAUDE em MEDICO, FARMACEUTICO e ENFERMEIRO. Ela é disjunta: um profissional não deve pertencer simultaneamente a duas dessas subclasses. A classificação é determinada pelo conselho de registro, como CRM, CRF ou COREN.

Os relacionamentos Tem, entre paciente e condição de saúde, e Utiliza, entre paciente e medicamento, representam vínculos que precisam guardar informações próprias. Por isso, no modelo relacional eles serão materializados como tabelas associativas.

Outro ponto importante é a distinção entre CONSULTA e ATENDIMENTO. São eventos diferentes. Ambos pertencem ao histórico do paciente, mas uma consulta não precisa gerar um atendimento e um atendimento não precisa apontar para uma consulta. Essa separação também foi refletida na implementação.”

**Transição:** “Com as entidades e os relacionamentos definidos, o próximo passo é transformar o EER em tabelas. O Integrante 4 apresenta esse mapeamento.”

## Integrante 4 — Modelo relacional e chaves

**Ação:** abrir `diagramas/RELACIONAL_FINAL.drawio.xml`. Mostrar PACIENTE, PROFISSIONAL_SAUDE, CONSULTA, ATENDIMENTO, AGENDAMENTO_PARAMETRO e MEDICAO_CLINICA.

**Fala sugerida**

“No modelo relacional, cada entidade principal é representada por uma tabela, e os relacionamentos são convertidos em chaves estrangeiras ou tabelas associativas, conforme a cardinalidade.

A implementação possui vinte tabelas. As chaves primárias identificam cada registro, enquanto as chaves estrangeiras mantêm os vínculos entre as tabelas. As tabelas de pessoas utilizam CPF como chave primária. Já eventos que podem ocorrer várias vezes, como consulta, atendimento, medição e uso de medicamento, possuem identificadores próprios.

Há também chaves primárias compostas. Em PACIENTE_CONDICAO, a chave é formada por CPF do paciente, identificador da condição e data de início. Isso permite registrar episódios diferentes da mesma condição ao longo do tempo. Em AGENDAMENTO_PARAMETRO, a chave combina o agendamento e o tipo de parâmetro, impedindo a repetição do mesmo parâmetro dentro do mesmo agendamento.

O diagrama relacional também evidencia as chaves estrangeiras, que ligam os registros e impedem referências a entidades inexistentes.”

**Transição:** “Além de representar os vínculos, o banco precisa bloquear combinações inválidas. O Integrante 5 vai mostrar essas garantias.”

## Integrante 5 — Integridade e correção de consulta/atendimento

**Ação:** apontar CONSULTA e ATENDIMENTO no diagrama relacional; depois, no terminal, mostrar a estrutura de ATENDIMENTO e a ausência da coluna `id_consulta`.

**Fala sugerida**

“Uma parte importante do trabalho foi transformar regras do minimundo em restrições do banco. Usamos chaves primárias, chaves estrangeiras, restrições CHECK, valores únicos e gatilhos específicos do PostgreSQL.

Um exemplo é ATENDIMENTO. Ele só pode ser registrado em uma de duas situações: realizado diretamente por um profissional de saúde, ou realizado por um estagiário com um profissional supervisor. A restrição CHECK impede que o registro fique sem executor ou misture as duas formas de execução.

Outro exemplo está na medição vinculada a um agendamento. As chaves estrangeiras compostas garantem que o paciente e o tipo de parâmetro correspondam ao agendamento e aos parâmetros previstos nele.

Também aplicamos uma correção importante: CONSULTA e ATENDIMENTO são independentes. A tabela ATENDIMENTO não possui mais `id_consulta`. Ambas referenciam diretamente o paciente, e o prontuário reúne os registros pelo CPF. Assim, podemos registrar uma consulta sem atendimento associado e um atendimento sem consulta associada.

Essa separação evita criar uma dependência que não faz parte da regra do sistema.”

**Transição:** “Com a estrutura do banco definida, vamos mostrar como a aplicação acessa esses dados. O Integrante 6 explica a arquitetura.”

## Integrante 6 — Arquitetura, API e backend

**Ação:** explicar a arquitetura e abrir `http://127.0.0.1:8080/docs` se o ambiente estiver ativo.

**Fala sugerida**

“A aplicação foi organizada em camadas. O usuário acessa o frontend no navegador. O Nginx serve os arquivos da interface e encaminha as requisições da API para o backend. O backend foi desenvolvido com FastAPI e SQLAlchemy, que fazem a comunicação com o PostgreSQL.

O Docker Compose coordena três serviços: banco PostgreSQL, backend e frontend com Nginx. Isso facilita iniciar o ambiente de forma reproduzível, sem precisar configurar cada componente manualmente.

A API oferece operações de consulta, inclusão, alteração e exclusão para as relações do banco. Ela também disponibiliza o prontuário do paciente e relatórios com consultas agregadas. A documentação Swagger permite visualizar e testar os endpoints.

A aplicação consulta o banco real da demonstração. Portanto, quando um registro é criado pela interface, ele é persistido no PostgreSQL, e não apenas exibido temporariamente no navegador.”

**Transição:** “Agora vamos acompanhar esse fluxo pela interface. O Integrante 7 fará a demonstração.”

## Integrante 7 — Demonstração do sistema

**Ação:** no navegador, abrir `http://127.0.0.1:8080`. Mostrar a visão geral e o prontuário da Marina Exemplo (fictícia). Em seguida selecionar Rafael Demonstração (fictício), que começa sem consultas e atendimentos, e cadastrar somente uma consulta para ele. Reabrir o prontuário para comprovar que a consulta aparece e o total de atendimentos continua zero.

**Fala sugerida**

“Esta é a interface do sistema. Na visão geral temos um painel com indicadores e atalhos para os módulos de cadastro e consulta.

Vamos abrir o prontuário de Marina Exemplo, que contém registros fictícios de consulta e atendimento. A tela reúne as informações do paciente e apresenta os históricos em áreas separadas.

Agora vamos selecionar Rafael Demonstração. No conjunto inicial de dados, ele ainda não possui consulta nem atendimento. Vamos ao módulo Consultas e cadastrar apenas uma consulta para ele, preenchendo data e hora, paciente, profissional responsável, estabelecimento e especialidade. Não vamos cadastrar um atendimento.

Ao retornar ao prontuário de Rafael, a consulta aparece no histórico, mas a quantidade de atendimentos continua em zero. Isso comprova na aplicação a regra que apresentamos no EER e no modelo relacional: consulta e atendimento são eventos independentes, ligados diretamente ao paciente.

A interface usa os metadados fornecidos pela API para montar listagens e formulários das relações. Os dados exibidos são inteiramente fictícios e servem exclusivamente para demonstrar o funcionamento acadêmico do projeto.”

**Passos do cadastro demonstrativo:** em Consultas → Novo registro, escolher Rafael Demonstração (CPF fictício `00000000002`), Profissional Simulado (`00000000003`) e Ambulatório de Demonstração; preencher uma data/hora válida, por exemplo `2026-12-03T09:30`, e uma especialidade como “Consulta independente demonstrativa”. Selecionar o estabelecimento pelo nome na lista, sem presumir o ID numérico. Salvar e voltar ao prontuário de Rafael. Não cadastrar atendimento para esse paciente durante a prova.

**Alternativa se a interface falhar:** abrir o Swagger em `http://127.0.0.1:8080/docs` e mostrar `GET /health`, `GET /api/meta` e `GET /api/prontuario/{patient_id}`. Não improvisar cadastros se a API estiver instável.

**Transição:** “Para concluir a demonstração, vamos sair da interface e verificar algumas consultas diretamente no banco.”

## Integrante 8 — Consultas SQL e conclusão

**Ação:** executar `bash scripts/CONSULTAS_TERMINAL_FEDORA.sh`. Se o tempo for curto, destacar Q7 e Q8 no arquivo `backend/sql/03_consultas_academicas.sql`.

**Fala sugerida**

“Além das operações da interface, o projeto contém oito consultas SQL para responder perguntas do domínio. Elas utilizam operações como JOIN, LEFT JOIN, filtros, ordenação e agregação.

Podemos destacar a consulta de atendimentos realizados por estagiários, que relaciona o paciente, o estagiário e o profissional supervisor. Outro exemplo é a quantidade de episódios de tratamento por paciente. Nessa consulta, o LEFT JOIN mantém também pacientes que ainda não possuem tratamentos registrados, e o COUNT considera apenas os registros encontrados.

As consultas são executadas diretamente no PostgreSQL, permitindo conferir os resultados no próprio banco. O sistema também possui testes automatizados para a API e verificações específicas de integridade no PostgreSQL.

Como ressalva, este é um protótipo acadêmico. Ele não implementa autenticação nem controles de acesso adequados para prontuários reais, portanto utiliza somente dados fictícios e não deve ser usado em contexto clínico real.

Com isso, concluímos a apresentação: partimos do modelo conceitual, chegamos ao modelo relacional, implementamos as regras no PostgreSQL e integramos o banco a uma aplicação demonstrável. Obrigado.”

---

## Sequência técnica da demonstração

### Antes de apresentar

1. Abrir o EER no diagrams.net e ajustar o zoom para permitir localizar o diagrama inteiro.
2. Abrir o relacional em outra aba do diagrams.net.
3. Preparar o sistema no Fedora com `bash scripts/SUPER_MEGA_FEDORA.sh preparar`.
4. Confirmar que os dados fictícios existem e que a interface e a API respondem.
5. Deixar um terminal pronto para as consultas SQL. Evitar digitar comandos longos durante as falas.

### Ordem recomendada na tela

1. EER: PACIENTE, entidades centrais, contato fraco e especialização.
2. EER: relacionamentos Tem e Utiliza; destacar CONSULTA e ATENDIMENTO separados.
3. Relacional: tabelas e PK/FK; destacar as chaves compostas.
4. PostgreSQL: mostrar que ATENDIMENTO não tem `id_consulta` e que há CHECK de executor.
5. Sistema: painel geral e prontuário da Marina Exemplo (fictícia).
6. Sistema: módulos de consultas e atendimentos.
7. Terminal: Q7 (atendimentos supervisionados) e Q8 (quantidade de tratamentos, incluindo pacientes sem episódios).
8. Encerrar com as limitações e a conclusão.

## Pontos técnicos que devem ser apresentados corretamente

- O repositório contém vinte tabelas e oito consultas SQL.
- O esquema atual possui 28 restrições de chave estrangeira.
- CONSULTA e ATENDIMENTO são independentes; não existe `id_consulta` em ATENDIMENTO.
- O CHECK de ATENDIMENTO exige profissional direto ou estagiário acompanhado de supervisor.
- As FKs compostas de MEDICAO_CLINICA garantem consistência entre paciente, agendamento e parâmetro previsto.
- A participação total de AGENDAMENTO em Contém está representada no EER, mas a regra “todo agendamento deve ter ao menos um parâmetro” não é integralmente garantida por uma FK comum no banco. Não afirmar que o PostgreSQL já impõe essa regra automaticamente.
- Os XMLs dos diagramas são reconstruções editáveis documentadas, não os arquivos originais do grupo. Não os apresentar como originais.
- Os quatro relatórios PDF e o PDF de apresentação registram a entrega anterior; em caso de divergência, conferir o esquema, o dicionário e os XMLs atuais.
- Usar somente dados fictícios. A aplicação não possui autenticação nem autorização adequada para dados clínicos reais.

## Resumo das oito consultas SQL (Q1–Q8)

| Consulta | O que demonstra | Conceito principal |
|---|---|---|
| Q1 | Evolução cronológica das medições de um paciente | JOIN e ordenação por data |
| Q2 | Medições fora dos limites de referência cadastrados | JOIN entre medição, paciente e parâmetro; comparação |
| Q3 | Medicamentos em uso no período atual | Filtro temporal e NULL |
| Q4 | Agendamentos pendentes, paciente, profissional e parâmetros previstos | JOIN e LEFT JOIN |
| Q5 | Quantidade de consultas por estabelecimento, inclusive zero | LEFT JOIN, COUNT e GROUP BY |
| Q6 | Condições de saúde e episódios por paciente | JOIN e chave composta |
| Q7 | Atendimentos feitos por estagiários e seus supervisores | JOIN de papéis distintos |
| Q8 | Quantidade de episódios de tratamento por paciente, inclusive zero | LEFT JOIN, COUNT e GROUP BY |

**Atenção ao significado:** Q8 conta episódios em `USO_MEDICAMENTO`, não medicamentos distintos. Q5 e Q8 usam LEFT JOIN para manter registros sem correspondência. Q2 só aponta medições fora dos limites quando os limites aplicáveis estão preenchidos.

## Perguntas que qualquer integrante deve saber responder

**Por que CPF é chave primária?**  
Porque o grupo escolheu um identificador natural para paciente, profissional e estagiário, evitando IDs artificiais nessas entidades.

**Por que CONTATO_EMERGENCIA tem CPF como PK e FK?**  
Porque o contato depende de um paciente e a regra adotada admite no máximo um contato de emergência por paciente.

**Por que CONSULTA não aponta para ATENDIMENTO?**  
Porque são eventos independentes. Ambos pertencem ao histórico do paciente, mas não existe obrigatoriedade de um gerar o outro.

**Como o banco controla o executor do atendimento?**  
Com uma restrição CHECK que aceita profissional direto ou estagiário acompanhado de supervisor, sem permitir combinações incompletas.

**Por que MEDICAO_CLINICA tem chaves estrangeiras compostas?**  
Para garantir que, quando a medição está associada a um agendamento, tanto o paciente quanto o tipo de parâmetro correspondam ao que foi agendado.

**O sistema pode ser usado com pacientes reais?**  
Não. É uma demonstração acadêmica sem autenticação, autorização e controles necessários para dados clínicos reais.
