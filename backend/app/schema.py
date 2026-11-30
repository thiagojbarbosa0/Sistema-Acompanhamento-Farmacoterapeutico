"""Relational mapping of Grupo 3's 20-table design (revised 2026-10-28)."""
from sqlalchemy import (
    MetaData, Table, Column, Integer, String, Text, Date, DateTime, Numeric,
    Boolean, ForeignKey, ForeignKeyConstraint, CheckConstraint, UniqueConstraint,
    func,
)

metadata = MetaData()

def idcol(name):
    return Column(name, Integer, primary_key=True, autoincrement=True)

def fk(name, target, *, nullable=False, ondelete='RESTRICT', primary_key=False):
    return Column(name, String(11) if name.startswith('cpf_') else Integer, ForeignKey(target, ondelete=ondelete), nullable=nullable,
                  primary_key=primary_key)

paciente = Table('paciente', metadata,
    Column('nome_completo', String(180), nullable=False),
    Column('data_nascimento', Date, nullable=False), Column('sexo_biologico', String(35)),
    Column('genero', String(60)), Column('cpf', String(11), nullable=False, primary_key=True),
    Column('rg', String(25)), Column('numero_cns', String(15), unique=True),
    Column('telefone', String(30)), Column('email', String(150)),
    Column('logradouro', String(180)), Column('numero_endereco', String(20)),
    Column('complemento', String(120)), Column('bairro', String(100)),
    Column('cidade', String(100)), Column('estado', String(2)), Column('cep', String(8)),
    Column('raca_cor', String(20)), Column('estado_civil', String(25)),
    Column('escolaridade', String(100)), Column('ocupacao', String(120)),
    Column('faixa_renda_familiar', String(80)),
    Column('possui_plano_saude', Boolean, nullable=False, server_default='false'),
    Column('operadora_plano_saude', String(140)),
    CheckConstraint("raca_cor IS NULL OR raca_cor IN ('branca','preta','parda','amarela','indígena')", name='ck_paciente_raca'),
    CheckConstraint("estado_civil IS NULL OR estado_civil IN ('solteiro','casado','união estável','divorciado','viúvo')", name='ck_paciente_civil'),
    CheckConstraint('possui_plano_saude OR operadora_plano_saude IS NULL', name='ck_plano'),
    CheckConstraint('length(cpf) = 11', name='ck_paciente_cpf_tamanho'),
    CheckConstraint('numero_cns IS NULL OR length(numero_cns) = 15', name='ck_paciente_cns_tamanho'),
)

# Uma ficha de contato por paciente (minimundo singular): não há id_contato adicional.
# A mesma coluna é a única PK e também FK, relação 1:0..1 com PACIENTE.
contato_emergencia = Table('contato_emergencia', metadata,
    fk('cpf_paciente', 'paciente.cpf', primary_key=True, ondelete='CASCADE'),
    Column('nome', String(180), nullable=False),
    Column('numero_telefone', String(30), nullable=False),
    Column('relacao_paciente', String(70), nullable=False))

profissional_saude = Table('profissional_saude', metadata,
    Column('nome_completo', String(180), nullable=False),
    Column('cpf', String(11), nullable=False, primary_key=True),
    Column('telefone', String(30)), Column('numero_registro', String(40), nullable=False),
    Column('conselho_registro', String(30), nullable=False),
    Column('especialidade_area_atuacao', String(160)),
    Column('instituicao_vinculo_principal', String(200)),
    UniqueConstraint('conselho_registro','numero_registro', name='uq_conselho_numero'),
    CheckConstraint('length(cpf) = 11', name='ck_profissional_cpf_tamanho'),
)

medico = Table('medico', metadata,
    fk('cpf_profissional', 'profissional_saude.cpf', primary_key=True, ondelete='CASCADE'))
farmaceutico = Table('farmaceutico', metadata,
    fk('cpf_profissional', 'profissional_saude.cpf', primary_key=True, ondelete='CASCADE'))
enfermeiro = Table('enfermeiro', metadata,
    fk('cpf_profissional', 'profissional_saude.cpf', primary_key=True, ondelete='CASCADE'))

estagiario = Table('estagiario', metadata,
    Column('nome_completo', String(180), nullable=False),
    Column('cpf', String(11), nullable=False, primary_key=True), Column('telefone', String(30)),
    Column('instituicao_ensino', String(200), nullable=False),
    Column('curso_formacao', String(150), nullable=False),
    CheckConstraint('length(cpf) = 11', name='ck_estagiario_cpf_tamanho'),
)

estabelecimento_saude = Table('estabelecimento_saude', metadata,
    idcol('id_estabelecimento'), Column('nome_estabelecimento', String(200), nullable=False),
    Column('logradouro', String(180)), Column('numero_endereco', String(20)),
    Column('complemento', String(120)), Column('bairro', String(100)),
    Column('cidade', String(100)), Column('estado', String(2)), Column('cep', String(8)),
    Column('tipo_estabelecimento', String(90)), Column('tipo_atendimento', String(20), nullable=False),
    CheckConstraint("tipo_atendimento IN ('público','privado')", name='ck_estabelecimento_tipo'),
)

consulta = Table('consulta', metadata,
    idcol('id_consulta'), Column('data_realizacao', DateTime, nullable=False),
    Column('especialidade_medica', String(150)),
    fk('cpf_paciente', 'paciente.cpf'),
    fk('cpf_profissional', 'profissional_saude.cpf'),
    fk('id_estabelecimento', 'estabelecimento_saude.id_estabelecimento'))

atendimento = Table('atendimento', metadata,
    idcol('id_atendimento'), Column('data_atendimento', DateTime, nullable=False),
    Column('observacoes', Text), fk('cpf_paciente', 'paciente.cpf'),
    fk('cpf_profissional_realiza', 'profissional_saude.cpf', nullable=True),
    fk('cpf_profissional_supervisiona', 'profissional_saude.cpf', nullable=True),
    fk('cpf_estagiario', 'estagiario.cpf', nullable=True),
    CheckConstraint('(' 
        '(cpf_profissional_realiza IS NOT NULL AND cpf_estagiario IS NULL AND cpf_profissional_supervisiona IS NULL) OR '
        '(cpf_profissional_realiza IS NULL AND cpf_estagiario IS NOT NULL AND cpf_profissional_supervisiona IS NOT NULL)'
        ')', name='ck_atendimento_executor'),
)

tipo_parametro = Table('tipo_parametro', metadata,
    idcol('id_tipo_parametro'), Column('nome_tipo', String(150), nullable=False, unique=True),
    Column('unidade_medida', String(50), nullable=False),
    Column('valor_ref_min', Numeric(12, 3)), Column('valor_ref_max', Numeric(12, 3)),
    Column('descricao_referencia', Text),
    fk('cpf_profissional_cadastro', 'profissional_saude.cpf', nullable=True),
    CheckConstraint('valor_ref_min IS NULL OR valor_ref_max IS NULL OR valor_ref_min <= valor_ref_max', name='ck_ref_intervalo'),
)

agendamento_medicao = Table('agendamento_medicao', metadata,
    idcol('id_agendamento'), Column('data_prevista', Date, nullable=False),
    Column('horario_previsto', String(5), nullable=False),
    Column('status', String(20), nullable=False, server_default='pendente'),
    Column('observacoes_orientacoes', Text),
    fk('cpf_paciente', 'paciente.cpf'),
    fk('cpf_profissional', 'profissional_saude.cpf'),
    UniqueConstraint('id_agendamento', 'cpf_paciente', name='uq_agendamento_paciente'),
    CheckConstraint("status IN ('pendente','realizado','cancelado')", name='ck_agendamento_status'),
    CheckConstraint("length(horario_previsto) = 5 AND substr(horario_previsto, 3, 1) = ':' "
                    "AND substr(horario_previsto, 1, 2) BETWEEN '00' AND '23' "
                    "AND substr(horario_previsto, 4, 2) BETWEEN '00' AND '59'", name='ck_horario_formato'),
)

agendamento_parametro = Table('agendamento_parametro', metadata,
    fk('id_agendamento', 'agendamento_medicao.id_agendamento', primary_key=True, ondelete='CASCADE'),
    fk('id_tipo_parametro', 'tipo_parametro.id_tipo_parametro', primary_key=True),
)

medicao_clinica = Table('medicao_clinica', metadata,
    idcol('id_medicao'), Column('valor', Numeric(14, 3), nullable=False),
    Column('data_hora', DateTime, nullable=False),
    fk('cpf_paciente', 'paciente.cpf'),
    fk('id_tipo_parametro', 'tipo_parametro.id_tipo_parametro'),
    Column('id_agendamento', Integer, nullable=True),
    # FK de duas colunas garante que tipo aferido consta no agendamento.
    ForeignKeyConstraint(['id_agendamento','id_tipo_parametro'],
        ['agendamento_parametro.id_agendamento','agendamento_parametro.id_tipo_parametro'],
        name='fk_medicao_parametro_previsto', ondelete='RESTRICT'),
    # FK composta adicional garante paciente correto, sem trigger e sem aceitar inconsistência.
    ForeignKeyConstraint(['id_agendamento','cpf_paciente'],
        ['agendamento_medicao.id_agendamento','agendamento_medicao.cpf_paciente'],
        name='fk_medicao_paciente_agendamento', ondelete='RESTRICT'),
)

medicamento = Table('medicamento', metadata,
    idcol('id_medicamento'), Column('nome_medicamento', String(180), nullable=False, unique=True))

uso_medicamento = Table('uso_medicamento', metadata,
    idcol('id_uso'), Column('dose_prescrita', String(110), nullable=False),
    Column('forma_farmaceutica', String(110), nullable=False),
    Column('via_administracao', String(100), nullable=False),
    Column('frequencia_uso', String(130), nullable=False),
    Column('instrucoes_adicionais', Text),
    Column('prescrito_por_profissional', Boolean, nullable=False, server_default='false'),
    Column('data_inicio', Date, nullable=False), Column('data_termino_prevista', Date),
    Column('data_termino_efetiva', Date),
    fk('cpf_paciente', 'paciente.cpf'),
    fk('id_medicamento', 'medicamento.id_medicamento'),
    fk('cpf_profissional', 'profissional_saude.cpf', nullable=True),
    CheckConstraint('data_termino_prevista IS NULL OR data_termino_prevista >= data_inicio', name='ck_termino_previsto'),
    CheckConstraint('data_termino_efetiva IS NULL OR data_termino_efetiva >= data_inicio', name='ck_termino_efetivo'),
    CheckConstraint('prescrito_por_profissional OR cpf_profissional IS NULL', name='ck_prescricao'),
)

reacao_alergica = Table('reacao_alergica', metadata,
    idcol('id_reacao'), Column('descricao_reacao', Text, nullable=False),
    Column('data_ocorrencia', Date),
    fk('cpf_paciente', 'paciente.cpf'),
    fk('id_medicamento', 'medicamento.id_medicamento', nullable=True),
)

condicao_saude = Table('condicao_saude', metadata,
    idcol('id_condicao'), Column('nome_condicao', String(180), nullable=False, unique=True),
    Column('tipo_condicao', String(20), nullable=False),
    CheckConstraint("tipo_condicao IN ('crônica','aguda')", name='ck_condicao_tipo'),
)

paciente_condicao = Table('paciente_condicao', metadata,
    fk('cpf_paciente', 'paciente.cpf', primary_key=True, ondelete='CASCADE'),
    fk('id_condicao', 'condicao_saude.id_condicao', primary_key=True),
    Column('data_inicio', Date, primary_key=True),
)

resultado_exame = Table('resultado_exame', metadata,
    idcol('id_resultado'), Column('nome_exame', String(180), nullable=False),
    Column('resultado_textual', Text, nullable=False),
    fk('cpf_paciente', 'paciente.cpf'),
)

TABLES = {table.name: table for table in metadata.sorted_tables}
assert len(TABLES) == 20
