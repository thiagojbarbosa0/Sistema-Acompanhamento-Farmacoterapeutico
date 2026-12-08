"""FastAPI CRUD API for all 20 relations; PostgreSQL is the delivery database."""
from contextlib import asynccontextmanager
from datetime import date, datetime
from decimal import Decimal
import re
from typing import Any
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, func, insert, update, delete, Integer, Boolean, Date, DateTime, Numeric
from sqlalchemy.exc import IntegrityError, DataError, StatementError
from .db import engine, initialize
from .schema import TABLES, paciente

@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize()
    yield

app = FastAPI(title='Farmacoterapia | Grupo 3', version='1.0.0',
              description='API CRUD de todas as 20 relações e prontuário agregado.', lifespan=lifespan)

# Frontend runs behind an Nginx same-origin proxy. CORS intentionally not wide open.

def table_or_404(name: str):
    table = TABLES.get(name)
    if table is None:
        raise HTTPException(404, 'Recurso desconhecido')
    return table


def key_columns(table):
    return list(table.primary_key.columns)


def key_filter(table, raw: str):
    cols = key_columns(table)
    values = raw.split(',')
    if len(cols) != len(values):
        raise HTTPException(422, f'Chave exige {len(cols)} componente(s), separados por vírgula')
    try:
        parsed = [coerce(col, val) for col, val in zip(cols, values)]
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, f'Chave inválida: {exc}') from exc
    return [col == val for col, val in zip(cols, parsed)]


def coerce(column, value: Any):
    if value is None:
        return None
    if isinstance(column.type, Boolean):
        if isinstance(value, bool): return value
        if value in (1, '1', 'true', 'True'): return True
        if value in (0, '0', 'false', 'False'): return False
        raise ValueError('booleano esperado')
    if isinstance(column.type, Integer):
        if isinstance(value, bool) or not re.fullmatch(r'-?\d+', str(value)):
            raise ValueError('inteiro esperado')
        return int(value)
    if isinstance(column.type, DateTime):
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
        # SQL columns have no timezone; rejecting offsets avoids silently shifting clinical event times.
        if parsed.tzinfo is not None:
            raise ValueError('data/hora sem fuso esperado; use AAAA-MM-DDTHH:MM:SS')
        return parsed
    if isinstance(column.type, Date):
        if isinstance(value, datetime):
            raise ValueError('data esperada, não data/hora')
        return value if isinstance(value, date) else date.fromisoformat(str(value))
    if isinstance(column.type, Numeric):
        parsed = Decimal(str(value))
        if not parsed.is_finite():
            raise ValueError('número finito esperado (NaN e infinito não são permitidos)')
        return parsed
    if not isinstance(value, str):
        raise ValueError('texto esperado')
    if column.name == 'cpf' or column.name.startswith('cpf_'):
        if not re.fullmatch(r'[0-9]{11}', value):
            raise ValueError('CPF deve conter exatamente 11 dígitos, sem pontuação')
    if column.name == 'horario_previsto':
        if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', value):
            raise ValueError('horário deve estar no formato HH:MM entre 00:00 e 23:59')
    if getattr(column.type, 'length', None) and len(value) > column.type.length:
        raise ValueError(f'texto excede {column.type.length} caracteres')
    return value


def validate_payload(table, payload, *, is_update=False):
    if not isinstance(payload, dict):
        raise HTTPException(422, 'Envie um objeto JSON')
    if not payload:
        raise HTTPException(422, 'Nenhum campo informado')
    pk = {c.name for c in key_columns(table)}
    result = {}
    for name, value in payload.items():
        if name not in table.c:
            raise HTTPException(422, f'Campo inexistente: {name}')
        if is_update and name in pk and any(col.name not in pk for col in table.c):
            raise HTTPException(422, 'Não é permitido alterar a chave primária desta relação')
        try:
            result[name] = coerce(table.c[name], value)
        except (ValueError, TypeError) as exc:
            raise HTTPException(422, f'{name}: {exc}') from exc
    return result


def rows(result):
    return jsonable_encoder([dict(row._mapping) for row in result])


def integrity_http(exc):
    """Translate PostgreSQL SQLSTATE/SQLite errors without exposing SQL or patient data."""
    orig_exc = getattr(exc, 'orig', exc)
    sqlstate = getattr(orig_exc, 'sqlstate', None)
    if sqlstate == '23505':
        return HTTPException(409, 'Registro duplicado: chave ou campo único já existe')
    if sqlstate == '23503':
        return HTTPException(409, 'Referência inválida ou registro utilizado por outra tabela')
    if sqlstate in ('23502', '23514') or (sqlstate and sqlstate.startswith('22')):
        return HTTPException(422, 'Dados inválidos ou não conformes às restrições de integridade')
    orig = str(orig_exc).lower()
    if 'unique' in orig or 'duplicate' in orig:
        return HTTPException(409, 'Registro duplicado: chave ou campo único já existe')
    if 'foreign key' in orig or 'violates foreign' in orig:
        return HTTPException(409, 'Referência inválida ou registro utilizado por outra tabela')
    if ('not null' in orig or 'check constraint' in orig or 'constraint failed' in orig):
        return HTTPException(422, 'Dados inválidos ou campos obrigatórios ausentes')
    return HTTPException(409, 'Operação rejeitada pelo banco de dados')


@app.get('/health')
def health():
    with engine.connect() as conn:
        conn.execute(select(func.count()).select_from(paciente)).scalar_one()
    return {'status': 'ok', 'database': engine.dialect.name}


@app.get('/api/meta')
def metadata_endpoint():
    result = {}
    for name, tbl in sorted(TABLES.items()):
        fields = []
        for col in tbl.c:
            fks = [{'table': fk.column.table.name, 'column': fk.column.name} for fk in col.foreign_keys]
            fields.append({'name': col.name, 'type': str(col.type),
                           'required': not col.nullable and not col.primary_key and col.server_default is None,
                           'primary_key': col.primary_key,
                           'auto': col.autoincrement is True,
                           'nullable': col.nullable, 'foreign_keys': fks})
        result[name] = {'primary_key': [c.name for c in key_columns(tbl)], 'fields': fields}
    return result


@app.get('/api/stats')
def stats():
    with engine.connect() as conn:
        counts = {name: conn.execute(select(func.count()).select_from(tbl)).scalar_one()
                  for name, tbl in TABLES.items()}
    return {'counts': counts, 'total_tables': len(TABLES)}


@app.get('/api/prontuario/{patient_id}')
def prontuario(patient_id: str, incluir_consultas: bool = True):
    with engine.connect() as conn:
        p = conn.execute(select(paciente).where(paciente.c.cpf == patient_id)).first()
        if p is None: raise HTTPException(404, 'Paciente não encontrado')
        related = ('contato_emergencia', 'consulta', 'atendimento',
                   'agendamento_medicao', 'medicao_clinica', 'uso_medicamento',
                   'reacao_alergica', 'paciente_condicao', 'resultado_exame')
        birth = p._mapping['data_nascimento']
        today = date.today()
        age = (today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day)))
        info = {'paciente': jsonable_encoder(dict(p._mapping)), 'idade': age}
        for name in related:
            if name == 'consulta' and not incluir_consultas:
                continue
            t = TABLES[name]
            info[name] = rows(conn.execute(select(t).where(t.c.cpf_paciente == patient_id).limit(1000)))
        return info


@app.get('/api/prontuario/{patient_id}/consultas')
def consultas_do_paciente(patient_id: str, limit: int = Query(10, ge=1, le=100),
                          offset: int = Query(0, ge=0)):
    consulta = TABLES['consulta']
    profissional = TABLES['profissional_saude']
    estabelecimento = TABLES['estabelecimento_saude']
    patient_filter = consulta.c.cpf_paciente == patient_id
    query = (
        select(consulta, profissional.c.nome_completo.label('profissional'),
               estabelecimento.c.nome_estabelecimento.label('estabelecimento'))
        .join(profissional, consulta.c.cpf_profissional == profissional.c.cpf)
        .join(estabelecimento, consulta.c.id_estabelecimento == estabelecimento.c.id_estabelecimento)
        .where(patient_filter)
        .order_by(consulta.c.data_realizacao.desc(), consulta.c.id_consulta.desc())
        .limit(limit).offset(offset)
    )
    with engine.connect() as conn:
        if conn.execute(select(paciente.c.cpf).where(paciente.c.cpf == patient_id)).first() is None:
            raise HTTPException(404, 'Paciente não encontrado')
        items = rows(conn.execute(query))
        total = conn.execute(select(func.count()).select_from(consulta).where(patient_filter)).scalar_one()
    return {'items': items, 'total': total, 'limit': limit, 'offset': offset}


@app.get('/api/relatorios/medicoes-fora-faixa')
def medicoes_fora_faixa(limit: int = Query(100, ge=1, le=500)):
    """Query 1: join medicao->parametro->paciente, comparing measured values with the reference."""
    m,t,p=TABLES['medicao_clinica'],TABLES['tipo_parametro'],TABLES['paciente']
    query=(select(m.c.id_medicao, p.c.nome_completo.label('paciente'),
                  t.c.nome_tipo.label('parametro'), m.c.valor,
                  t.c.unidade_medida,t.c.valor_ref_min,t.c.valor_ref_max,m.c.data_hora)
           .join(t,m.c.id_tipo_parametro==t.c.id_tipo_parametro)
           .join(p,m.c.cpf_paciente==p.c.cpf)
           .where(
               ((t.c.valor_ref_min.is_not(None)) & (m.c.valor < t.c.valor_ref_min))
               | ((t.c.valor_ref_max.is_not(None)) & (m.c.valor > t.c.valor_ref_max))
           )
           .order_by(m.c.data_hora.desc()).limit(limit))
    with engine.connect() as conn: return {'items':rows(conn.execute(query))}


@app.get('/api/relatorios/tratamentos-ativos')
def tratamentos_ativos(limit: int = Query(100, ge=1, le=500)):
    """Query 2: started episodes with no effective end and no expired planned end."""
    u,m,p=TABLES['uso_medicamento'],TABLES['medicamento'],TABLES['paciente']
    now=func.current_date()
    query=(select(u.c.id_uso,p.c.nome_completo.label('paciente'),
                  m.c.nome_medicamento,u.c.dose_prescrita,u.c.frequencia_uso,
                  u.c.data_inicio,u.c.data_termino_prevista,u.c.data_termino_efetiva)
           .join(m,u.c.id_medicamento==m.c.id_medicamento)
           .join(p,u.c.cpf_paciente==p.c.cpf)
           .where(u.c.data_inicio<=now,
                  (u.c.data_termino_prevista.is_(None))|(u.c.data_termino_prevista>=now),
                  u.c.data_termino_efetiva.is_(None))
           .order_by(u.c.data_inicio.desc()).limit(limit))
    with engine.connect() as conn: return {'items':rows(conn.execute(query))}


@app.get('/api/relatorios/agendamentos-pendentes')
def agendamentos_pendentes(limit: int = Query(100, ge=1, le=500)):
    """Query 3: pending schedules with patient and professional names."""
    a,p,prof=TABLES['agendamento_medicao'],TABLES['paciente'],TABLES['profissional_saude']
    query=(select(a.c.id_agendamento,a.c.data_prevista,a.c.horario_previsto,
                  p.c.nome_completo.label('paciente'),prof.c.nome_completo.label('profissional'),a.c.status)
           .join(p,a.c.cpf_paciente==p.c.cpf)
           .join(prof,a.c.cpf_profissional==prof.c.cpf)
           .where(a.c.status=='pendente')
           .order_by(a.c.data_prevista,a.c.horario_previsto).limit(limit))
    with engine.connect() as conn: return {'items':rows(conn.execute(query))}


@app.get('/api/relatorios/consultas-por-estabelecimento')
def consultas_por_estabelecimento():
    """Query 4: grouped consultations and count by establishment."""
    c,e=TABLES['consulta'],TABLES['estabelecimento_saude']
    query=(select(e.c.id_estabelecimento,e.c.nome_estabelecimento,
                  func.count(c.c.id_consulta).label('total_consultas'))
           .select_from(e.outerjoin(c,c.c.id_estabelecimento==e.c.id_estabelecimento))
           .group_by(e.c.id_estabelecimento,e.c.nome_estabelecimento)
           .order_by(func.count(c.c.id_consulta).desc()))
    with engine.connect() as conn: return {'items':rows(conn.execute(query))}


@app.get('/api/{resource}')
def list_resource(resource: str, limit: int = Query(100, ge=1, le=500),
                  offset: int = Query(0, ge=0),
                  filter_by: str | None = None, filter_value: str | None = None):
    t = table_or_404(resource)
    statement = select(t)
    count_stmt = select(func.count()).select_from(t)
    if filter_by is not None:
        if filter_by not in t.c or filter_value is None:
            raise HTTPException(422, 'Filtro inválido: informe coluna existente e filter_value')
        try: cond = t.c[filter_by] == coerce(t.c[filter_by], filter_value)
        except (ValueError, TypeError) as exc: raise HTTPException(422, str(exc)) from exc
        statement = statement.where(cond)
        count_stmt = count_stmt.where(cond)
    statement = statement.order_by(*key_columns(t)).limit(limit).offset(offset)
    with engine.connect() as conn:
        return {'items': rows(conn.execute(statement)), 'total': conn.execute(count_stmt).scalar_one(),
                'limit': limit, 'offset': offset}


@app.get('/api/{resource}/{key}')
def get_resource(resource: str, key: str):
    t = table_or_404(resource)
    with engine.connect() as conn:
        record = conn.execute(select(t).where(*key_filter(t, key))).first()
        if record is None: raise HTTPException(404, 'Registro não encontrado')
        return jsonable_encoder(dict(record._mapping))


@app.post('/api/{resource}', status_code=201)
def create_resource(resource: str, payload: dict[str, Any]):
    t = table_or_404(resource)
    data = validate_payload(t, payload)
    try:
        with engine.begin() as conn:
            record = conn.execute(insert(t).values(**data).returning(*t.c)).first()
        return jsonable_encoder(dict(record._mapping))
    except (IntegrityError, DataError, StatementError) as exc:
        raise integrity_http(exc) from exc


@app.put('/api/{resource}/{key}')
@app.patch('/api/{resource}/{key}')
def update_resource(resource: str, key: str, payload: dict[str, Any]):
    t = table_or_404(resource)
    data = validate_payload(t, payload, is_update=True)
    try:
        with engine.begin() as conn:
            record = conn.execute(update(t).where(*key_filter(t, key))
                                  .values(**data).returning(*t.c)).first()
        if record is None: raise HTTPException(404, 'Registro não encontrado')
        return jsonable_encoder(dict(record._mapping))
    except (IntegrityError, DataError, StatementError) as exc:
        raise integrity_http(exc) from exc


@app.delete('/api/{resource}/{key}', status_code=204)
def delete_resource(resource: str, key: str):
    t = table_or_404(resource)
    try:
        with engine.begin() as conn:
            record = conn.execute(delete(t).where(*key_filter(t, key)).returning(*key_columns(t))).first()
        if record is None: raise HTTPException(404, 'Registro não encontrado')
        return Response(status_code=204)
    except (IntegrityError, DataError, StatementError) as exc:
        raise integrity_http(exc) from exc
