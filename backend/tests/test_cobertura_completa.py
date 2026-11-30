"""End-to-end HTTP CRUD smoke over every table (SQLite with FK constraints enabled).
PostgreSQL-specific triggers remain covered separately by app.check_postgres.
"""

def test_crud_http_for_all_20_tables(client):
    all_tables = set(client.get('/api/meta').json())
    created = []
    def insert(table, **data):
        res = client.post('/api/' + table, json=data)
        assert res.status_code == 201, (table, res.status_code, res.text)
        record = res.json()
        created.append((table, record))
        return record

    p = insert('paciente', nome_completo='Paciente CRUD 20', cpf='51111111111', data_nascimento='1991-01-01')
    contato = insert('contato_emergencia', cpf_paciente=p['cpf'], nome='Pessoa CRUD',
                     numero_telefone='81999999999', relacao_paciente='irmão')
    med_prof = insert('profissional_saude', nome_completo='Médico CRUD', cpf='52222222222',
                      numero_registro='CRM-CRUD-1', conselho_registro='CRM')
    far_prof = insert('profissional_saude', nome_completo='Farmacêutica CRUD', cpf='53333333333',
                      numero_registro='CRF-CRUD-1', conselho_registro='CRF')
    enf_prof = insert('profissional_saude', nome_completo='Enfermeira CRUD', cpf='54444444444',
                      numero_registro='COREN-CRUD-1', conselho_registro='COREN')
    insert('medico', cpf_profissional=med_prof['cpf'])
    insert('farmaceutico', cpf_profissional=far_prof['cpf'])
    insert('enfermeiro', cpf_profissional=enf_prof['cpf'])
    e = insert('estagiario', nome_completo='Estagiária CRUD', cpf='55555555555',
               instituicao_ensino='Faculdade exemplo', curso_formacao='Farmácia')
    estab = insert('estabelecimento_saude', nome_estabelecimento='Hospital CRUD', tipo_atendimento='privado')
    insert('consulta', data_realizacao='2026-11-03T09:00:00', cpf_paciente=p['cpf'],
                 cpf_profissional=med_prof['cpf'], id_estabelecimento=estab['id_estabelecimento'])
    insert('atendimento', data_atendimento='2026-11-03T09:10:00', cpf_paciente=p['cpf'],
           cpf_estagiario=e['cpf'], cpf_profissional_supervisiona=far_prof['cpf'])
    tipo = insert('tipo_parametro', nome_tipo='Parâmetro exclusivo CRUD', unidade_medida='u')
    ag = insert('agendamento_medicao', data_prevista='2026-11-05', horario_previsto='11:15',
                cpf_paciente=p['cpf'], cpf_profissional=far_prof['cpf'])
    insert('agendamento_parametro', id_agendamento=ag['id_agendamento'],
           id_tipo_parametro=tipo['id_tipo_parametro'])
    insert('medicao_clinica', valor=15, data_hora='2026-11-05T11:20:00',
           cpf_paciente=p['cpf'], id_tipo_parametro=tipo['id_tipo_parametro'],
           id_agendamento=ag['id_agendamento'])
    med = insert('medicamento', nome_medicamento='Medicamento CRUD')
    insert('uso_medicamento', cpf_paciente=p['cpf'], id_medicamento=med['id_medicamento'],
           dose_prescrita='1 un', forma_farmaceutica='comprimido', via_administracao='oral',
           frequencia_uso='diária', data_inicio='2026-11-01')
    insert('reacao_alergica', cpf_paciente=p['cpf'], descricao_reacao='Registro fictício CRUD',
           id_medicamento=med['id_medicamento'])
    cond = insert('condicao_saude', nome_condicao='Condição única CRUD', tipo_condicao='aguda')
    insert('paciente_condicao', cpf_paciente=p['cpf'], id_condicao=cond['id_condicao'],
           data_inicio='2026-11-03')
    insert('resultado_exame', cpf_paciente=p['cpf'], nome_exame='Exame CRUD',
           resultado_textual='Valor simulado')

    assert set(table for table, _ in created) == all_tables
    meta = client.get('/api/meta').json()
    for table, record in created:
        pk = ','.join(str(record[k]) for k in meta[table]['primary_key'])
        get = client.get('/api/' + table + '/' + pk)
        assert get.status_code == 200, (table, 'GET', get.text)
        # Smoke PATCH/PUT. For subtype/association with only PK fields use unchanged PK,
        # otherwise exercise an actual non-key modification to avoid mutating referential keys.
        regular_fields = [f for f in meta[table]['fields'] if not f['primary_key']]
        if regular_fields:
            field = next((f for f in regular_fields if not f['foreign_keys'] and f['type'].startswith('VARCHAR')), None)
            if field and field['name'] not in ('cpf', 'numero_cns', 'status', 'tipo_atendimento', 'raca_cor',
                                               'estado_civil', 'tipo_condicao', 'conselho_registro',
                                               'horario_previsto', 'nome_tipo'):
                value = 'Atualizado CRUD'
                patch = {field['name']: value}
            else:
                field = next((f for f in regular_fields if f['name'] in record and record[f['name']] is not None), None)
                patch = {field['name']: record[field['name']]} if field else {}
        else:
            field = meta[table]['fields'][0]
            patch = {field['name']: record[field['name']]}
        if not patch:
            continue
        resp = client.patch('/api/' + table + '/' + pk, json=patch)
        assert resp.status_code == 200, (table, 'PATCH', patch, resp.text)
        resp = client.put('/api/' + table + '/' + pk, json=patch)
        assert resp.status_code == 200, (table, 'PUT', patch, resp.text)

    # Delete in reverse dependency order. The special sequence of subtypes is deliberately not adjacent
    # to patients, so referenced rows remain until all referencing rows are gone.
    for table, record in reversed(created):
        pk = ','.join(str(record[k]) for k in meta[table]['primary_key'])
        res = client.delete('/api/' + table + '/' + pk)
        assert res.status_code == 204, (table, 'DELETE', res.status_code, res.text)
        assert client.get('/api/' + table + '/' + pk).status_code == 404
