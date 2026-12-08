# Dicionário de dados — modelo físico definitivo

Cada tabela tem exatamente uma declaração de chave primária, embora ela possa ter várias colunas.

| Tabela | Finalidade | PK | FKs |
|---|---|---|---|
| `condicao_saude` | Catálogo de condições de saúde | `id_condicao` | — |
| `estabelecimento_saude` | Unidade onde ocorre consulta | `id_estabelecimento` | — |
| `estagiario` | Estagiários | `cpf` | — |
| `medicamento` | Catálogo de medicamentos | `id_medicamento` | — |
| `paciente` | Dados cadastrais e sociodemográficos do paciente | `cpf` | — |
| `profissional_saude` | Profissionais de saúde | `cpf` | — |
| `agendamento_medicao` | Coleta planejada | `id_agendamento` | cpf_paciente -> paciente.cpf, cpf_profissional -> profissional_saude.cpf |
| `consulta` | Consultas realizadas | `id_consulta` | cpf_paciente -> paciente.cpf, cpf_profissional -> profissional_saude.cpf, id_estabelecimento -> estabelecimento_saude.id_estabelecimento |
| `contato_emergencia` | Contato de emergência: entidade fraca de PACIENTE (zero ou um por paciente) | `cpf_paciente` | cpf_paciente -> paciente.cpf |
| `enfermeiro` | Especialização COREN | `cpf_profissional` | cpf_profissional -> profissional_saude.cpf |
| `farmaceutico` | Especialização CRF | `cpf_profissional` | cpf_profissional -> profissional_saude.cpf |
| `medico` | Especialização CRM | `cpf_profissional` | cpf_profissional -> profissional_saude.cpf |
| `paciente_condicao` | Condição em um paciente com data/episódio | `cpf_paciente, id_condicao, data_inicio` | cpf_paciente -> paciente.cpf, id_condicao -> condicao_saude.id_condicao |
| `reacao_alergica` | Histórico de reações, eventualmente por medicamento | `id_reacao` | cpf_paciente -> paciente.cpf, id_medicamento -> medicamento.id_medicamento |
| `resultado_exame` | Exames e resultados textuais | `id_resultado` | cpf_paciente -> paciente.cpf |
| `tipo_parametro` | Tipos e referências das medições | `id_tipo_parametro` | cpf_profissional_cadastro -> profissional_saude.cpf |
| `uso_medicamento` | Episódios de uso com datas e doses | `id_uso` | cpf_paciente -> paciente.cpf, cpf_profissional -> profissional_saude.cpf, id_medicamento -> medicamento.id_medicamento |
| `agendamento_parametro` | Parâmetros planejados para a coleta | `id_agendamento, id_tipo_parametro` | id_agendamento -> agendamento_medicao.id_agendamento, id_tipo_parametro -> tipo_parametro.id_tipo_parametro |
| `atendimento` | Atendimento direto ou supervisionado | `id_atendimento` | cpf_estagiario -> estagiario.cpf, cpf_paciente -> paciente.cpf, cpf_profissional_realiza -> profissional_saude.cpf, cpf_profissional_supervisiona -> profissional_saude.cpf |
| `medicao_clinica` | Valores clínicos aferidos | `id_medicao` | `cpf_paciente` → `paciente.cpf`; `id_tipo_parametro` → `tipo_parametro.id_tipo_parametro`; (`id_agendamento`, `cpf_paciente`) → (`agendamento_medicao.id_agendamento`, `agendamento_medicao.cpf_paciente`); (`id_agendamento`, `id_tipo_parametro`) → (`agendamento_parametro.id_agendamento`, `agendamento_parametro.id_tipo_parametro`) |

## Atributos de cada relação

### `condicao_saude`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_condicao` | `INTEGER` | PK, NOT NULL |
| `nome_condicao` | `VARCHAR(180)` | NOT NULL, UNIQUE |
| `tipo_condicao` | `VARCHAR(20)` | NOT NULL |

### `estabelecimento_saude`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_estabelecimento` | `INTEGER` | PK, NOT NULL |
| `nome_estabelecimento` | `VARCHAR(200)` | NOT NULL |
| `logradouro` | `VARCHAR(180)` | — |
| `numero_endereco` | `VARCHAR(20)` | — |
| `complemento` | `VARCHAR(120)` | — |
| `bairro` | `VARCHAR(100)` | — |
| `cidade` | `VARCHAR(100)` | — |
| `estado` | `VARCHAR(2)` | — |
| `cep` | `VARCHAR(8)` | — |
| `tipo_estabelecimento` | `VARCHAR(90)` | — |
| `tipo_atendimento` | `VARCHAR(20)` | NOT NULL |

### `estagiario`

| Coluna | Tipo | Integridade |
|---|---|---|
| `nome_completo` | `VARCHAR(180)` | NOT NULL |
| `cpf` | `VARCHAR(11)` | PK, NOT NULL |
| `telefone` | `VARCHAR(30)` | — |
| `instituicao_ensino` | `VARCHAR(200)` | NOT NULL |
| `curso_formacao` | `VARCHAR(150)` | NOT NULL |

### `medicamento`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_medicamento` | `INTEGER` | PK, NOT NULL |
| `nome_medicamento` | `VARCHAR(180)` | NOT NULL, UNIQUE |

### `paciente`

| Coluna | Tipo | Integridade |
|---|---|---|
| `nome_completo` | `VARCHAR(180)` | NOT NULL |
| `data_nascimento` | `DATE` | NOT NULL |
| `sexo_biologico` | `VARCHAR(35)` | — |
| `genero` | `VARCHAR(60)` | — |
| `cpf` | `VARCHAR(11)` | PK, NOT NULL |
| `rg` | `VARCHAR(25)` | — |
| `numero_cns` | `VARCHAR(15)` | UNIQUE |
| `telefone` | `VARCHAR(30)` | — |
| `email` | `VARCHAR(150)` | — |
| `logradouro` | `VARCHAR(180)` | — |
| `numero_endereco` | `VARCHAR(20)` | — |
| `complemento` | `VARCHAR(120)` | — |
| `bairro` | `VARCHAR(100)` | — |
| `cidade` | `VARCHAR(100)` | — |
| `estado` | `VARCHAR(2)` | — |
| `cep` | `VARCHAR(8)` | — |
| `raca_cor` | `VARCHAR(20)` | — |
| `estado_civil` | `VARCHAR(25)` | — |
| `escolaridade` | `VARCHAR(100)` | — |
| `ocupacao` | `VARCHAR(120)` | — |
| `faixa_renda_familiar` | `VARCHAR(80)` | — |
| `possui_plano_saude` | `BOOLEAN` | NOT NULL, DEFAULT |
| `operadora_plano_saude` | `VARCHAR(140)` | — |

### `profissional_saude`

| Coluna | Tipo | Integridade |
|---|---|---|
| `nome_completo` | `VARCHAR(180)` | NOT NULL |
| `cpf` | `VARCHAR(11)` | PK, NOT NULL |
| `telefone` | `VARCHAR(30)` | — |
| `numero_registro` | `VARCHAR(40)` | NOT NULL |
| `conselho_registro` | `VARCHAR(30)` | NOT NULL |
| `especialidade_area_atuacao` | `VARCHAR(160)` | — |
| `instituicao_vinculo_principal` | `VARCHAR(200)` | — |

### `agendamento_medicao`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_agendamento` | `INTEGER` | PK, NOT NULL |
| `data_prevista` | `DATE` | NOT NULL |
| `horario_previsto` | `VARCHAR(5)` | NOT NULL |
| `status` | `VARCHAR(20)` | NOT NULL, DEFAULT |
| `observacoes_orientacoes` | `TEXT` | — |
| `cpf_paciente` | `VARCHAR(11)` | FK, NOT NULL |
| `cpf_profissional` | `VARCHAR(11)` | FK, NOT NULL |

### `consulta`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_consulta` | `INTEGER` | PK, NOT NULL |
| `data_realizacao` | `DATETIME` | NOT NULL |
| `especialidade_medica` | `VARCHAR(150)` | — |
| `cpf_paciente` | `VARCHAR(11)` | FK, NOT NULL |
| `cpf_profissional` | `VARCHAR(11)` | FK, NOT NULL |
| `id_estabelecimento` | `INTEGER` | FK, NOT NULL |

### `contato_emergencia`

| Coluna | Tipo | Integridade |
|---|---|---|
| `cpf_paciente` | `VARCHAR(11)` | PK, FK, NOT NULL |
| `nome` | `VARCHAR(180)` | NOT NULL |
| `numero_telefone` | `VARCHAR(30)` | NOT NULL |
| `relacao_paciente` | `VARCHAR(70)` | NOT NULL |

### `enfermeiro`

| Coluna | Tipo | Integridade |
|---|---|---|
| `cpf_profissional` | `VARCHAR(11)` | PK, FK, NOT NULL |

### `farmaceutico`

| Coluna | Tipo | Integridade |
|---|---|---|
| `cpf_profissional` | `VARCHAR(11)` | PK, FK, NOT NULL |

### `medico`

| Coluna | Tipo | Integridade |
|---|---|---|
| `cpf_profissional` | `VARCHAR(11)` | PK, FK, NOT NULL |

### `paciente_condicao`

| Coluna | Tipo | Integridade |
|---|---|---|
| `cpf_paciente` | `VARCHAR(11)` | PK, FK, NOT NULL |
| `id_condicao` | `INTEGER` | PK, FK, NOT NULL |
| `data_inicio` | `DATE` | PK, NOT NULL |

### `reacao_alergica`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_reacao` | `INTEGER` | PK, NOT NULL |
| `descricao_reacao` | `TEXT` | NOT NULL |
| `data_ocorrencia` | `DATE` | — |
| `cpf_paciente` | `VARCHAR(11)` | FK, NOT NULL |
| `id_medicamento` | `INTEGER` | FK |

### `resultado_exame`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_resultado` | `INTEGER` | PK, NOT NULL |
| `nome_exame` | `VARCHAR(180)` | NOT NULL |
| `resultado_textual` | `TEXT` | NOT NULL |
| `cpf_paciente` | `VARCHAR(11)` | FK, NOT NULL |

### `tipo_parametro`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_tipo_parametro` | `INTEGER` | PK, NOT NULL |
| `nome_tipo` | `VARCHAR(150)` | NOT NULL, UNIQUE |
| `unidade_medida` | `VARCHAR(50)` | NOT NULL |
| `valor_ref_min` | `NUMERIC(12, 3)` | — |
| `valor_ref_max` | `NUMERIC(12, 3)` | — |
| `descricao_referencia` | `TEXT` | — |
| `cpf_profissional_cadastro` | `VARCHAR(11)` | FK |

### `uso_medicamento`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_uso` | `INTEGER` | PK, NOT NULL |
| `dose_prescrita` | `VARCHAR(110)` | NOT NULL |
| `forma_farmaceutica` | `VARCHAR(110)` | NOT NULL |
| `via_administracao` | `VARCHAR(100)` | NOT NULL |
| `frequencia_uso` | `VARCHAR(130)` | NOT NULL |
| `instrucoes_adicionais` | `TEXT` | — |
| `prescrito_por_profissional` | `BOOLEAN` | NOT NULL, DEFAULT |
| `data_inicio` | `DATE` | NOT NULL |
| `data_termino_prevista` | `DATE` | — |
| `data_termino_efetiva` | `DATE` | — |
| `cpf_paciente` | `VARCHAR(11)` | FK, NOT NULL |
| `id_medicamento` | `INTEGER` | FK, NOT NULL |
| `cpf_profissional` | `VARCHAR(11)` | FK |

### `agendamento_parametro`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_agendamento` | `INTEGER` | PK, FK, NOT NULL |
| `id_tipo_parametro` | `INTEGER` | PK, FK, NOT NULL |

### `atendimento`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_atendimento` | `INTEGER` | PK, NOT NULL |
| `data_atendimento` | `DATETIME` | NOT NULL |
| `observacoes` | `TEXT` | — |
| `cpf_paciente` | `VARCHAR(11)` | FK, NOT NULL |
| `cpf_profissional_realiza` | `VARCHAR(11)` | FK |
| `cpf_profissional_supervisiona` | `VARCHAR(11)` | FK |
| `cpf_estagiario` | `VARCHAR(11)` | FK |

### `medicao_clinica`

| Coluna | Tipo | Integridade |
|---|---|---|
| `id_medicao` | `INTEGER` | PK, NOT NULL |
| `valor` | `NUMERIC(14, 3)` | NOT NULL |
| `data_hora` | `DATETIME` | NOT NULL |
| `cpf_paciente` | `VARCHAR(11)` | FK, NOT NULL |
| `id_tipo_parametro` | `INTEGER` | FK, NOT NULL |
| `id_agendamento` | `INTEGER` | FK |
