"""Integration checks for PostgreSQL-only triggers; all inserted data is rolled back.

Run INSIDE a healthy Compose stack: docker compose exec backend python -m app.check_postgres
"""
from datetime import date, datetime
from uuid import uuid4
from sqlalchemy import delete, inspect, insert, select, update
from sqlalchemy.exc import DBAPIError
from .db import engine, initialize
from .schema import TABLES


def main():
    initialize()
    if engine.dialect.name != 'postgresql':
        raise SystemExit('Este teste requer PostgreSQL, não SQLite.')
    schema = inspect(engine)
    for table, other in (('consulta', 'atendimento'), ('atendimento', 'consulta')):
        assert not any(fk['referred_table'] == other for fk in schema.get_foreign_keys(table))
    assert 'id_consulta' not in {column['name'] for column in schema.get_columns('atendimento')}
    n=0
    # CPF-like eleven-digit synthetic strings; the database tests format length only.
    seed=str(uuid4().int % 10_000_000_000).zfill(10)
    cpf1='1'+seed
    cpf2='2'+seed
    cpf3='3'+seed
    with engine.connect() as conn:
        txn=conn.begin()
        try:
            def add(t, **values):
                tab=TABLES[t]
                return dict(conn.execute(insert(tab).values(**values).returning(*tab.c)).one()._mapping)

            def rejected(label, action):
                nonlocal n
                savepoint=conn.begin_nested()
                try:
                    action()
                except DBAPIError as exc:
                    savepoint.rollback()
                    sqlstate=getattr(getattr(exc,'orig',None),'sqlstate',None)
                    if sqlstate not in ('23514','23503','23505'):
                        raise AssertionError(f'{label}: rejeição SQL inesperada {sqlstate}') from exc
                    n+=1
                    print('OK - bloqueio:',label,'(',sqlstate,')')
                else:
                    savepoint.rollback()
                    raise AssertionError(f'{label}: operação deveria ter sido rejeitada')

            prof=add('profissional_saude',nome_completo='Profissional Teste PostgreSQL',
                     cpf=cpf1,numero_registro='TEST-'+seed,conselho_registro='CRM')
            pid=prof['cpf']
            add('medico',cpf_profissional=pid)
            rejected('Subclasses disjuntas',lambda:add('farmaceutico',cpf_profissional=pid))
            rejected('Atualização incompatível do conselho', lambda:conn.execute(
                update(TABLES['profissional_saude']).where(
                    TABLES['profissional_saude'].c.cpf==pid).values(conselho_registro='CRF')))
            prof2=add('profissional_saude',nome_completo='Profissional Teste CRF',
                      cpf=cpf2,numero_registro='TEST2-'+seed,conselho_registro='CRF')
            rejected('Subclasse incompatível com conselho',lambda:add('medico',cpf_profissional=prof2['cpf']))

            pat1=add('paciente',nome_completo='Paciente A Simulado',cpf=cpf3,
                     data_nascimento=date(1990,2,3))
            pat2=add('paciente',nome_completo='Paciente B Simulado',
                     cpf='4'+seed,data_nascimento=date(1980,1,1))
            loc=add('estabelecimento_saude',nome_estabelecimento='Estabelecimento Teste',tipo_atendimento='privado')
            con=add('consulta',data_realizacao=datetime(2026,10,27,9),cpf_paciente=pat1['cpf'],
                    cpf_profissional=pid,id_estabelecimento=loc['id_estabelecimento'])
            consultas = TABLES['consulta']
            consulta_do_paciente = select(consultas.c.id_consulta).where(
                consultas.c.cpf_paciente == pat1['cpf'])
            assert conn.execute(consulta_do_paciente).scalars().all() == [con['id_consulta']]
            add('atendimento', data_atendimento=datetime(2026,10,27,10),
                cpf_paciente=pat1['cpf'], cpf_profissional_realiza=pid)
            assert conn.execute(consulta_do_paciente).scalars().all() == [con['id_consulta']]
            removed = conn.execute(delete(consultas).where(
                consultas.c.id_consulta == con['id_consulta']).returning(consultas.c.id_consulta))
            assert removed.scalar_one() == con['id_consulta']
            print('OK - consulta independente, inclusive após registrar atendimento para o mesmo paciente.')
            t=add('tipo_parametro',nome_tipo='Teste clínico '+seed,unidade_medida='un',valor_ref_min=0,valor_ref_max=100)
            t2=add('tipo_parametro',nome_tipo='Outro teste '+seed,unidade_medida='un',valor_ref_min=0,valor_ref_max=100)
            ag=add('agendamento_medicao',data_prevista=date(2026,11,1),horario_previsto='11:00',
                   cpf_paciente=pat1['cpf'],cpf_profissional=pid)
            add('agendamento_parametro',id_agendamento=ag['id_agendamento'],id_tipo_parametro=t['id_tipo_parametro'])
            rejected('Medição com parâmetro não previsto',lambda:add('medicao_clinica',
                valor=10,data_hora=datetime(2026,11,1,11),cpf_paciente=pat1['cpf'],
                id_tipo_parametro=t2['id_tipo_parametro'],id_agendamento=ag['id_agendamento']))
            rejected('Medição de paciente diferente',lambda:add('medicao_clinica',
                valor=10,data_hora=datetime(2026,11,1,11),cpf_paciente=pat2['cpf'],
                id_tipo_parametro=t['id_tipo_parametro'],id_agendamento=ag['id_agendamento']))
            rejected('Atendimento sem executor',lambda:add('atendimento',
                data_atendimento=datetime(2026,11,1,11),cpf_paciente=pat1['cpf']))
            assert n==6, n
            print(f'{n} regras críticas rejeitaram dados inválidos, como esperado.')
        finally:
            txn.rollback()
            print('Todos os registros deste teste foram revertidos via ROLLBACK.')

if __name__=='__main__':main()
