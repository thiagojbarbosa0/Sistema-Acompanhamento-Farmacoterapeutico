"""Insert safe, wholly invented demonstration data. Idempotent on a fresh database."""
from datetime import date, datetime, timedelta
from sqlalchemy import insert, select, func
from .db import engine, initialize
from .schema import TABLES

def seed():
    initialize()
    with engine.begin() as conn:
        if conn.execute(select(func.count()).select_from(TABLES['paciente'])).scalar_one() > 0:
            print('Base já contém pacientes: nenhuma informação foi alterada.');return
        def put(table, **data):
            t=TABLES[table]
            return dict(conn.execute(insert(t).values(**data).returning(*t.c)).first()._mapping)
        p=put('paciente',nome_completo='Marina Exemplo (fictícia)',data_nascimento=date(1988,4,17),
              cpf='00000000001',numero_cns='000000000000001',telefone='(81) 90000-0001',
              cidade='Recife',estado='PE',raca_cor='parda',estado_civil='solteiro',
              possui_plano_saude=False)
        q=put('paciente',nome_completo='Rafael Demonstração (fictício)',data_nascimento=date(1997,7,8),
              cpf='00000000002',numero_cns='000000000000002',cidade='Recife',estado='PE',
              possui_plano_saude=False)
        pro=put('profissional_saude',nome_completo='Profissional Simulado',cpf='00000000003',
                telefone='(81) 90000-0003',numero_registro='DEMO-001',conselho_registro='CRF',
                especialidade_area_atuacao='Farmácia clínica')
        put('farmaceutico',cpf_profissional=pro['cpf'])
        est=put('estagiario',nome_completo='Estagiária Simulada',cpf='00000000004',
                instituicao_ensino='Universidade Fictícia',curso_formacao='Farmácia')
        loc=put('estabelecimento_saude',nome_estabelecimento='Ambulatório de Demonstração',
                cidade='Recife',estado='PE',tipo_estabelecimento='clínica',tipo_atendimento='público')
        put('consulta',data_realizacao=datetime.now().replace(second=0,microsecond=0)-timedelta(days=2),
                cpf_paciente=p['cpf'],cpf_profissional=pro['cpf'],
                id_estabelecimento=loc['id_estabelecimento'],especialidade_medica='Acompanhamento clínico')
        put('atendimento',data_atendimento=datetime.now().replace(second=0,microsecond=0)-timedelta(days=2),
            observacoes='Exemplo de atendimento supervisionado; sem dados reais.',
            cpf_paciente=p['cpf'],cpf_estagiario=est['cpf'],
            cpf_profissional_supervisiona=pro['cpf'])
        put('contato_emergencia',nome='Contato Exemplo',numero_telefone='(81) 90000-0005',
            relacao_paciente='irmã',cpf_paciente=p['cpf'])
        t=put('tipo_parametro',nome_tipo='Glicemia capilar (referência demonstrativa)',unidade_medida='mg/dL',
              valor_ref_min=70,valor_ref_max=140,cpf_profissional_cadastro=pro['cpf'],
              descricao_referencia='Faixa fictícia apenas para demonstrar consulta SQL; não usar em decisões clínicas.')
        ag=put('agendamento_medicao',data_prevista=date.today()+timedelta(days=4),horario_previsto='09:00',
               cpf_paciente=p['cpf'],cpf_profissional=pro['cpf'],status='pendente',
               observacoes_orientacoes='Agendamento fictício')
        put('agendamento_parametro',id_agendamento=ag['id_agendamento'],id_tipo_parametro=t['id_tipo_parametro'])
        put('medicao_clinica',valor=158,data_hora=datetime.now().replace(second=0,microsecond=0)-timedelta(days=2),
            cpf_paciente=p['cpf'],id_tipo_parametro=t['id_tipo_parametro'])
        med=put('medicamento',nome_medicamento='Medicamento Demonstrativo A')
        put('uso_medicamento',dose_prescrita='1 comprimido',forma_farmaceutica='comprimido',
            via_administracao='oral',frequencia_uso='1 vez ao dia',data_inicio=date.today()-timedelta(days=10),
            prescrito_por_profissional=True,cpf_paciente=p['cpf'],
            id_medicamento=med['id_medicamento'],cpf_profissional=pro['cpf'])
        put('reacao_alergica',descricao_reacao='Reação fictícia para demonstração',cpf_paciente=q['cpf'])
        cond=put('condicao_saude',nome_condicao='Condição simulada',tipo_condicao='crônica')
        put('paciente_condicao',cpf_paciente=p['cpf'],id_condicao=cond['id_condicao'],
            data_inicio=date.today()-timedelta(days=30))
        put('resultado_exame',nome_exame='Exame simulado',resultado_textual='Resultados inventados para teste.',
            cpf_paciente=p['cpf'])
    print('Dados inteiramente fictícios inseridos com sucesso.')

if __name__ == '__main__': seed()
