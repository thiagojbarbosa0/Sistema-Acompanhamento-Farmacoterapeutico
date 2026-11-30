-- Grupo 3: DDL correspondente ao modelo relacional definitivo (CPF como PK de pessoas).
-- Não execute em banco pré-existente sem migração. O backend também cria as tabelas automaticamente.
-- Use 02_integrity.sql após este script para instalar triggers específicos do PostgreSQL.
BEGIN;


CREATE TABLE condicao_saude (
	id_condicao SERIAL NOT NULL, 
	nome_condicao VARCHAR(180) NOT NULL, 
	tipo_condicao VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id_condicao), 
	CONSTRAINT ck_condicao_tipo CHECK (tipo_condicao IN ('crônica','aguda')), 
	UNIQUE (nome_condicao)
);


CREATE TABLE estabelecimento_saude (
	id_estabelecimento SERIAL NOT NULL, 
	nome_estabelecimento VARCHAR(200) NOT NULL, 
	logradouro VARCHAR(180), 
	numero_endereco VARCHAR(20), 
	complemento VARCHAR(120), 
	bairro VARCHAR(100), 
	cidade VARCHAR(100), 
	estado VARCHAR(2), 
	cep VARCHAR(8), 
	tipo_estabelecimento VARCHAR(90), 
	tipo_atendimento VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id_estabelecimento), 
	CONSTRAINT ck_estabelecimento_tipo CHECK (tipo_atendimento IN ('público','privado'))
);


CREATE TABLE estagiario (
	nome_completo VARCHAR(180) NOT NULL, 
	cpf VARCHAR(11) NOT NULL, 
	telefone VARCHAR(30), 
	instituicao_ensino VARCHAR(200) NOT NULL, 
	curso_formacao VARCHAR(150) NOT NULL, 
	PRIMARY KEY (cpf), 
	CONSTRAINT ck_estagiario_cpf_tamanho CHECK (length(cpf) = 11)
);


CREATE TABLE medicamento (
	id_medicamento SERIAL NOT NULL, 
	nome_medicamento VARCHAR(180) NOT NULL, 
	PRIMARY KEY (id_medicamento), 
	UNIQUE (nome_medicamento)
);


CREATE TABLE paciente (
	nome_completo VARCHAR(180) NOT NULL, 
	data_nascimento DATE NOT NULL, 
	sexo_biologico VARCHAR(35), 
	genero VARCHAR(60), 
	cpf VARCHAR(11) NOT NULL, 
	rg VARCHAR(25), 
	numero_cns VARCHAR(15), 
	telefone VARCHAR(30), 
	email VARCHAR(150), 
	logradouro VARCHAR(180), 
	numero_endereco VARCHAR(20), 
	complemento VARCHAR(120), 
	bairro VARCHAR(100), 
	cidade VARCHAR(100), 
	estado VARCHAR(2), 
	cep VARCHAR(8), 
	raca_cor VARCHAR(20), 
	estado_civil VARCHAR(25), 
	escolaridade VARCHAR(100), 
	ocupacao VARCHAR(120), 
	faixa_renda_familiar VARCHAR(80), 
	possui_plano_saude BOOLEAN DEFAULT 'false' NOT NULL, 
	operadora_plano_saude VARCHAR(140), 
	PRIMARY KEY (cpf), 
	CONSTRAINT ck_paciente_raca CHECK (raca_cor IS NULL OR raca_cor IN ('branca','preta','parda','amarela','indígena')), 
	CONSTRAINT ck_paciente_civil CHECK (estado_civil IS NULL OR estado_civil IN ('solteiro','casado','união estável','divorciado','viúvo')), 
	CONSTRAINT ck_plano CHECK (possui_plano_saude OR operadora_plano_saude IS NULL), 
	CONSTRAINT ck_paciente_cpf_tamanho CHECK (length(cpf) = 11), 
	CONSTRAINT ck_paciente_cns_tamanho CHECK (numero_cns IS NULL OR length(numero_cns) = 15), 
	UNIQUE (numero_cns)
);


CREATE TABLE profissional_saude (
	nome_completo VARCHAR(180) NOT NULL, 
	cpf VARCHAR(11) NOT NULL, 
	telefone VARCHAR(30), 
	numero_registro VARCHAR(40) NOT NULL, 
	conselho_registro VARCHAR(30) NOT NULL, 
	especialidade_area_atuacao VARCHAR(160), 
	instituicao_vinculo_principal VARCHAR(200), 
	PRIMARY KEY (cpf), 
	CONSTRAINT uq_conselho_numero UNIQUE (conselho_registro, numero_registro), 
	CONSTRAINT ck_profissional_cpf_tamanho CHECK (length(cpf) = 11)
);


CREATE TABLE agendamento_medicao (
	id_agendamento SERIAL NOT NULL, 
	data_prevista DATE NOT NULL, 
	horario_previsto VARCHAR(5) NOT NULL, 
	status VARCHAR(20) DEFAULT 'pendente' NOT NULL, 
	observacoes_orientacoes TEXT, 
	cpf_paciente VARCHAR(11) NOT NULL, 
	cpf_profissional VARCHAR(11) NOT NULL, 
	PRIMARY KEY (id_agendamento), 
	CONSTRAINT uq_agendamento_paciente UNIQUE (id_agendamento, cpf_paciente), 
	CONSTRAINT ck_agendamento_status CHECK (status IN ('pendente','realizado','cancelado')), 
	CONSTRAINT ck_horario_formato CHECK (length(horario_previsto) = 5 AND substr(horario_previsto, 3, 1) = ':' AND substr(horario_previsto, 1, 2) BETWEEN '00' AND '23' AND substr(horario_previsto, 4, 2) BETWEEN '00' AND '59'), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(cpf_profissional) REFERENCES profissional_saude (cpf) ON DELETE RESTRICT
);


CREATE TABLE consulta (
	id_consulta SERIAL NOT NULL, 
	data_realizacao TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	especialidade_medica VARCHAR(150), 
	cpf_paciente VARCHAR(11) NOT NULL, 
	cpf_profissional VARCHAR(11) NOT NULL, 
	id_estabelecimento INTEGER NOT NULL, 
	PRIMARY KEY (id_consulta), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(cpf_profissional) REFERENCES profissional_saude (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(id_estabelecimento) REFERENCES estabelecimento_saude (id_estabelecimento) ON DELETE RESTRICT
);


CREATE TABLE contato_emergencia (
	cpf_paciente VARCHAR(11) NOT NULL, 
	nome VARCHAR(180) NOT NULL, 
	numero_telefone VARCHAR(30) NOT NULL, 
	relacao_paciente VARCHAR(70) NOT NULL, 
	PRIMARY KEY (cpf_paciente), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE CASCADE
);


CREATE TABLE enfermeiro (
	cpf_profissional VARCHAR(11) NOT NULL, 
	PRIMARY KEY (cpf_profissional), 
	FOREIGN KEY(cpf_profissional) REFERENCES profissional_saude (cpf) ON DELETE CASCADE
);


CREATE TABLE farmaceutico (
	cpf_profissional VARCHAR(11) NOT NULL, 
	PRIMARY KEY (cpf_profissional), 
	FOREIGN KEY(cpf_profissional) REFERENCES profissional_saude (cpf) ON DELETE CASCADE
);


CREATE TABLE medico (
	cpf_profissional VARCHAR(11) NOT NULL, 
	PRIMARY KEY (cpf_profissional), 
	FOREIGN KEY(cpf_profissional) REFERENCES profissional_saude (cpf) ON DELETE CASCADE
);


CREATE TABLE paciente_condicao (
	cpf_paciente VARCHAR(11) NOT NULL, 
	id_condicao INTEGER NOT NULL, 
	data_inicio DATE NOT NULL, 
	PRIMARY KEY (cpf_paciente, id_condicao, data_inicio), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE CASCADE, 
	FOREIGN KEY(id_condicao) REFERENCES condicao_saude (id_condicao) ON DELETE RESTRICT
);


CREATE TABLE reacao_alergica (
	id_reacao SERIAL NOT NULL, 
	descricao_reacao TEXT NOT NULL, 
	data_ocorrencia DATE, 
	cpf_paciente VARCHAR(11) NOT NULL, 
	id_medicamento INTEGER, 
	PRIMARY KEY (id_reacao), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(id_medicamento) REFERENCES medicamento (id_medicamento) ON DELETE RESTRICT
);


CREATE TABLE resultado_exame (
	id_resultado SERIAL NOT NULL, 
	nome_exame VARCHAR(180) NOT NULL, 
	resultado_textual TEXT NOT NULL, 
	cpf_paciente VARCHAR(11) NOT NULL, 
	PRIMARY KEY (id_resultado), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE RESTRICT
);


CREATE TABLE tipo_parametro (
	id_tipo_parametro SERIAL NOT NULL, 
	nome_tipo VARCHAR(150) NOT NULL, 
	unidade_medida VARCHAR(50) NOT NULL, 
	valor_ref_min NUMERIC(12, 3), 
	valor_ref_max NUMERIC(12, 3), 
	descricao_referencia TEXT, 
	cpf_profissional_cadastro VARCHAR(11), 
	PRIMARY KEY (id_tipo_parametro), 
	CONSTRAINT ck_ref_intervalo CHECK (valor_ref_min IS NULL OR valor_ref_max IS NULL OR valor_ref_min <= valor_ref_max), 
	UNIQUE (nome_tipo), 
	FOREIGN KEY(cpf_profissional_cadastro) REFERENCES profissional_saude (cpf) ON DELETE RESTRICT
);


CREATE TABLE uso_medicamento (
	id_uso SERIAL NOT NULL, 
	dose_prescrita VARCHAR(110) NOT NULL, 
	forma_farmaceutica VARCHAR(110) NOT NULL, 
	via_administracao VARCHAR(100) NOT NULL, 
	frequencia_uso VARCHAR(130) NOT NULL, 
	instrucoes_adicionais TEXT, 
	prescrito_por_profissional BOOLEAN DEFAULT 'false' NOT NULL, 
	data_inicio DATE NOT NULL, 
	data_termino_prevista DATE, 
	data_termino_efetiva DATE, 
	cpf_paciente VARCHAR(11) NOT NULL, 
	id_medicamento INTEGER NOT NULL, 
	cpf_profissional VARCHAR(11), 
	PRIMARY KEY (id_uso), 
	CONSTRAINT ck_termino_previsto CHECK (data_termino_prevista IS NULL OR data_termino_prevista >= data_inicio), 
	CONSTRAINT ck_termino_efetivo CHECK (data_termino_efetiva IS NULL OR data_termino_efetiva >= data_inicio), 
	CONSTRAINT ck_prescricao CHECK (prescrito_por_profissional OR cpf_profissional IS NULL), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(id_medicamento) REFERENCES medicamento (id_medicamento) ON DELETE RESTRICT, 
	FOREIGN KEY(cpf_profissional) REFERENCES profissional_saude (cpf) ON DELETE RESTRICT
);


CREATE TABLE agendamento_parametro (
	id_agendamento INTEGER NOT NULL, 
	id_tipo_parametro INTEGER NOT NULL, 
	PRIMARY KEY (id_agendamento, id_tipo_parametro), 
	FOREIGN KEY(id_agendamento) REFERENCES agendamento_medicao (id_agendamento) ON DELETE CASCADE, 
	FOREIGN KEY(id_tipo_parametro) REFERENCES tipo_parametro (id_tipo_parametro) ON DELETE RESTRICT
);


CREATE TABLE atendimento (
	id_atendimento SERIAL NOT NULL, 
	data_atendimento TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	observacoes TEXT, 
	cpf_paciente VARCHAR(11) NOT NULL, 
	cpf_profissional_realiza VARCHAR(11), 
	cpf_profissional_supervisiona VARCHAR(11), 
	cpf_estagiario VARCHAR(11), 
	PRIMARY KEY (id_atendimento), 
	CONSTRAINT ck_atendimento_executor CHECK (((cpf_profissional_realiza IS NOT NULL AND cpf_estagiario IS NULL AND cpf_profissional_supervisiona IS NULL) OR (cpf_profissional_realiza IS NULL AND cpf_estagiario IS NOT NULL AND cpf_profissional_supervisiona IS NOT NULL))), 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(cpf_profissional_realiza) REFERENCES profissional_saude (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(cpf_profissional_supervisiona) REFERENCES profissional_saude (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(cpf_estagiario) REFERENCES estagiario (cpf) ON DELETE RESTRICT
);


CREATE TABLE medicao_clinica (
	id_medicao SERIAL NOT NULL, 
	valor NUMERIC(14, 3) NOT NULL, 
	data_hora TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	cpf_paciente VARCHAR(11) NOT NULL, 
	id_tipo_parametro INTEGER NOT NULL, 
	id_agendamento INTEGER, 
	PRIMARY KEY (id_medicao), 
	CONSTRAINT fk_medicao_parametro_previsto FOREIGN KEY(id_agendamento, id_tipo_parametro) REFERENCES agendamento_parametro (id_agendamento, id_tipo_parametro) ON DELETE RESTRICT, 
	CONSTRAINT fk_medicao_paciente_agendamento FOREIGN KEY(id_agendamento, cpf_paciente) REFERENCES agendamento_medicao (id_agendamento, cpf_paciente) ON DELETE RESTRICT, 
	FOREIGN KEY(cpf_paciente) REFERENCES paciente (cpf) ON DELETE RESTRICT, 
	FOREIGN KEY(id_tipo_parametro) REFERENCES tipo_parametro (id_tipo_parametro) ON DELETE RESTRICT
);

COMMIT;
