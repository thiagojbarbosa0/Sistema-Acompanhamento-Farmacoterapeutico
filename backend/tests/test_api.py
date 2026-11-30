"""Automated SQLite API contract tests. PostgreSQL trigger tests must run in Docker."""
def add(client, t, body, status=201):
    r=client.post('/api/'+t,json=body)
    assert r.status_code==status, (t, r.status_code, r.text)
    return r.json()

def test_20_relations_and_endpoint_metadata(client):
    data=client.get('/api/meta').json()
    assert len(data)==20
    assert sorted(data['paciente_condicao']['primary_key'])==['cpf_paciente','data_inicio','id_condicao']
    assert client.get('/health').json()['status']=='ok'

def test_realistic_full_workflow_and_integrity(client):
    p=add(client,'paciente',{'nome_completo':'Paciente Fictícia Teste','data_nascimento':'1995-04-22','cpf':'12345678901','numero_cns':'123456789012345','raca_cor':'parda','possui_plano_saude':False})
    p2=add(client,'paciente',{'nome_completo':'Outro Paciente Fictício','data_nascimento':'2000-05-01','cpf':'12345678902'})
    idp=p['cpf']
    prof=add(client,'profissional_saude',{'nome_completo':'Profissional Teste','cpf':'23456789012','numero_registro':'11223','conselho_registro':'CRF'})
    pid=prof['cpf']
    add(client,'farmaceutico',{'cpf_profissional':pid})
    estag=add(client,'estagiario',{'nome_completo':'Estagiária Teste','cpf':'34567890123','instituicao_ensino':'Instituição Fictícia','curso_formacao':'Farmácia'})
    local=add(client,'estabelecimento_saude',{'nome_estabelecimento':'Clínica Simulada','tipo_atendimento':'público'})
    add(client,'consulta',{'data_realizacao':'2026-10-28T09:00:00','cpf_paciente':idp,'cpf_profissional':pid,'id_estabelecimento':local['id_estabelecimento']})
    atendimento=add(client,'atendimento',{'data_atendimento':'2026-10-28T09:00:00','cpf_paciente':idp,'cpf_estagiario':estag['cpf'],'cpf_profissional_supervisiona':pid})
    assert atendimento['cpf_profissional_realiza'] is None
    fail=client.post('/api/atendimento',json={'data_atendimento':'2026-10-28T09:00:00','cpf_paciente':idp,'cpf_estagiario':estag['cpf']})
    assert fail.status_code==422
    add(client,'atendimento',{'data_atendimento':'2026-10-28T09:45:00','cpf_paciente':idp,'cpf_profissional_realiza':pid})
    contato=add(client,'contato_emergencia',{'nome':'Pessoa de Contato','numero_telefone':'81999999999','relacao_paciente':'cônjuge','cpf_paciente':idp})
    assert client.post('/api/contato_emergencia',json={'cpf_paciente':idp,'nome':'Duplicado','numero_telefone':'81900000000','relacao_paciente':'irmão'}).status_code==409
    tipo=add(client,'tipo_parametro',{'nome_tipo':'Glicemia capilar','unidade_medida':'mg/dL','valor_ref_min':70,'valor_ref_max':140,'cpf_profissional_cadastro':pid})
    outro_tipo=add(client,'tipo_parametro',{'nome_tipo':'Saturação O2','unidade_medida':'%','valor_ref_min':90,'valor_ref_max':100})
    agenda=add(client,'agendamento_medicao',{'data_prevista':'2026-11-01','horario_previsto':'09:30','cpf_paciente':idp,'cpf_profissional':pid})
    aid=agenda['id_agendamento']
    add(client,'agendamento_parametro',{'id_agendamento':aid,'id_tipo_parametro':tipo['id_tipo_parametro']})
    med=add(client,'medicao_clinica',{'valor':'114.5','data_hora':'2026-11-01T09:35:00','cpf_paciente':idp,'id_tipo_parametro':tipo['id_tipo_parametro'],'id_agendamento':aid})
    assert med['valor']==114.5 or med['valor']=='114.500'
    assert client.post('/api/medicao_clinica',json={'valor':95,'data_hora':'2026-11-01T09:36:00','cpf_paciente':idp,'id_tipo_parametro':outro_tipo['id_tipo_parametro'],'id_agendamento':aid}).status_code==409
    assert client.post('/api/medicao_clinica',json={'valor':95,'data_hora':'2026-11-01T09:37:00','cpf_paciente':p2['cpf'],'id_tipo_parametro':tipo['id_tipo_parametro'],'id_agendamento':aid}).status_code==409
    add(client,'medicao_clinica',{'valor':95,'data_hora':'2026-11-01T09:38:00','cpf_paciente':idp,'id_tipo_parametro':outro_tipo['id_tipo_parametro']})
    medic=add(client,'medicamento',{'nome_medicamento':'Medicamento Fictício'})
    use={'dose_prescrita':'1 comprimido','forma_farmaceutica':'comprimido','via_administracao':'oral','frequencia_uso':'1 vez ao dia','prescrito_por_profissional':True,'data_inicio':'2026-01-01','cpf_paciente':idp,'id_medicamento':medic['id_medicamento'],'cpf_profissional':pid}
    add(client,'uso_medicamento',use)
    add(client,'uso_medicamento',{**use,'data_inicio':'2026-06-01'})
    add(client,'reacao_alergica',{'descricao_reacao':'Urticária (dado fictício)','cpf_paciente':idp,'id_medicamento':medic['id_medicamento']})
    cond=add(client,'condicao_saude',{'nome_condicao':'Hipertensão simulada','tipo_condicao':'crônica'})
    key=f'{idp},{cond["id_condicao"]},2026-01-01'
    add(client,'paciente_condicao',{'cpf_paciente':idp,'id_condicao':cond['id_condicao'],'data_inicio':'2026-01-01'})
    assert client.get('/api/paciente_condicao/'+key).status_code==200
    ex=add(client,'resultado_exame',{'nome_exame':'Hemograma simulado','resultado_textual':'Resultados fictícios 12 g/dL','cpf_paciente':idp})
    assert client.get(f'/api/prontuario/{idp}').json()['paciente']['nome_completo']=='Paciente Fictícia Teste'
    assert len(client.get(f'/api/prontuario/{idp}').json()['uso_medicamento'])==2
    assert len(client.get(f'/api/consulta?filter_by=cpf_paciente&filter_value={idp}').json()['items'])==1
    assert client.patch(f'/api/resultado_exame/{ex["id_resultado"]}',json={'resultado_textual':'Revisado'}).json()['resultado_textual']=='Revisado'
    assert client.delete(f'/api/contato_emergencia/{contato["cpf_paciente"]}').status_code==204
    assert client.delete(f'/api/paciente/{idp}').status_code==409
    assert client.post('/api/paciente',json={'nome_completo':'Duplicata','data_nascimento':'1995-01-01','cpf':'12345678901'}).status_code==409
    assert client.post('/api/agendamento_medicao',json={'data_prevista':'2026-11-01','horario_previsto':'26:77','cpf_paciente':idp,'cpf_profissional':pid}).status_code==422

def test_all_relations_list_and_crud_handlers(client):
    names=client.get('/api/meta').json().keys()
    for n in names:
        r=client.get('/api/'+n)
        assert r.status_code==200, n
        assert 'items' in r.json()
    assert client.get('/api/inexistente').status_code==404
    assert client.post('/api/paciente',json={'bad_column':'bad'}).status_code==422
    assert client.get('/api/medico/not-an-integer').status_code==422
    assert client.get('/api/stats').json()['total_tables']==20

def test_composite_pk_association_update(client):
    # This test creates its own data and does not depend on test execution order.
    p=add(client, 'paciente', {'nome_completo':'Paciente da chave composta',
          'data_nascimento':'1981-01-20','cpf':'19999999999'})
    cond=add(client, 'condicao_saude', {'nome_condicao':'Condição da chave composta',
          'tipo_condicao':'aguda'})
    first=add(client, 'paciente_condicao', {
         'cpf_paciente':p['cpf'],'id_condicao':cond['id_condicao'],
         'data_inicio':'2026-01-01'})
    old=f"{first['cpf_paciente']},{first['id_condicao']},{first['data_inicio']}"
    changed=client.patch('/api/paciente_condicao/'+old,json={'data_inicio':'2026-01-02'})
    assert changed.status_code==200, changed.text
    assert changed.json()['data_inicio']=='2026-01-02'
    assert client.get('/api/paciente_condicao/'+old).status_code==404
    assert client.get(f"/api/paciente_condicao/{p['cpf']},{cond['id_condicao']},2026-01-02").status_code==200


def test_analytics_endpoints(client):
    for slug in ('medicoes-fora-faixa', 'tratamentos-ativos',
                 'agendamentos-pendentes', 'consultas-por-estabelecimento'):
        response=client.get('/api/relatorios/'+slug)
        assert response.status_code==200, (slug,response.text)
        assert isinstance(response.json()['items'],list)


def test_metadata_unique_pk_and_contact_contract(client):
    tables=client.get('/api/meta').json()
    assert len(tables)==20
    assert tables['contato_emergencia']['primary_key']==['cpf_paciente']
    assert {x['name'] for x in tables['contato_emergencia']['fields']}=={
        'cpf_paciente','nome','numero_telefone','relacao_paciente'}
    for name,spec in tables.items():
        assert spec['primary_key'],name
        assert all(x['name']!='id_contato' for x in spec['fields']),name
    assert client.get('/api/resultado_exame/999999999').status_code==404


def test_independent_consultations_and_paginated_patient_history(client):
    patient = '90000000101'
    other = '90000000102'
    professional = '90000000103'
    for cpf in (patient, other):
        add(client, 'paciente', {'cpf': cpf, 'nome_completo': 'Paciente histórico fictício',
                                'data_nascimento': '1990-01-01'})
    add(client, 'profissional_saude', {'cpf': professional, 'nome_completo': 'Profissional histórico',
                                      'numero_registro': 'TEST-HIST', 'conselho_registro': 'CRM'})
    location = add(client, 'estabelecimento_saude', {'nome_estabelecimento': 'Local histórico',
                                                    'tipo_atendimento': 'público'})
    history_url = f'/api/prontuario/{patient}/consultas'
    assert client.get(history_url).json()['total'] == 0
    assert client.get('/api/prontuario/90000000104/consultas').status_code == 404

    consultation = {'data_realizacao': '2026-11-30T09:00:00', 'cpf_paciente': patient,
                    'cpf_profissional': professional, 'id_estabelecimento': location['id_estabelecimento']}
    items = [add(client, 'consulta', consultation) for _ in range(31)]
    add(client, 'consulta', {**consultation, 'cpf_paciente': other})
    record_url = f'/api/prontuario/{patient}'
    before = client.get(record_url).json()
    assert len(before['consulta']) == 31 and before['atendimento'] == []
    summary = client.get(record_url, params={'incluir_consultas': 'false'}).json()
    assert 'consulta' not in summary and summary['atendimento'] == []

    encounter = {'data_atendimento': '2026-11-30T10:00:00', 'cpf_paciente': patient,
                 'cpf_profissional_realiza': professional}
    add(client, 'atendimento', {**encounter, 'id_consulta': items[0]['id_consulta']}, status=422)
    saved = add(client, 'atendimento', encounter)
    assert 'id_consulta' not in saved
    url = f"/api/atendimento/{saved['id_atendimento']}"
    assert client.patch(url, json={'id_consulta': None}).status_code == 422

    after = client.get(record_url).json()
    assert after['consulta'] == before['consulta'] and after['atendimento'] == [saved]
    first = client.get(history_url, params={'limit': 30}).json()
    second = client.get(history_url, params={'limit': 30, 'offset': 30}).json()
    expected_ids = [item['id_consulta'] for item in reversed(items)]
    assert first['total'] == second['total'] == 31
    assert [item['id_consulta'] for item in first['items'] + second['items']] == expected_ids
    assert second['items'][0]['profissional'] == 'Profissional histórico'
    assert second['items'][0]['estabelecimento'] == 'Local histórico'
