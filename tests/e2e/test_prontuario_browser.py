import os
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright


@pytest.mark.skipif(not os.getenv('FARMACO_E2E_URL'), reason='Requer um Compose de teste com seed fictício')
def test_consulta_no_prontuario_antes_e_depois_do_atendimento():
    base_url = os.environ['FARMACO_E2E_URL'].rstrip('/')
    target = urlsplit(base_url)
    assert target.scheme == 'http' and target.hostname in {'localhost', '127.0.0.1'}
    assert not target.username and not target.password

    # O teste usa somente um paciente fictício novo, em um volume descartável com seed.
    cpf = f'000{uuid4().int % 10**8:08d}'
    name = f'Paciente E2E {cpf}'
    first_consultation = 'Consulta sem atendimento'
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(base_url=base_url)
        page.goto('/')
        expect(page.get_by_text('API e PostgreSQL: OK')).to_be_visible()
        seed = page.request.get('/api/paciente/00000000002')
        assert seed.ok and seed.json()['nome_completo'] == 'Rafael Demonstração (fictício)'
        professional = page.request.get('/api/profissional_saude/00000000003')
        assert professional.ok and professional.json()['nome_completo'] == 'Profissional Simulado'
        locations = page.request.get('/api/estabelecimento_saude', params={
            'filter_by': 'nome_estabelecimento', 'filter_value': 'Ambulatório de Demonstração',
        }).json()['items']
        assert len(locations) == 1
        establishment = locations[0]['id_estabelecimento']

        def create(resource, data):
            response = page.request.post(f'/api/{resource}', data=data)
            assert response.status == 201, response.text()

        def open_record():
            patient = page.get_by_label('Paciente', exact=True)
            expect(patient.locator(f'option[value="{cpf}"]')).to_be_attached()
            patient.select_option(cpf)
            page.get_by_role('button', name='Consultar', exact=True).click()
            expect(page.locator('#patientSummary')).to_contain_text(name)

        create('paciente', {'cpf': cpf, 'nome_completo': name, 'data_nascimento': '1990-01-01'})
        page.reload()
        open_record()
        history = page.get_by_role('region', name='Histórico de consultas')
        expect(history).to_contain_text('Nenhuma consulta registrada')

        page.get_by_role('navigation').get_by_role('button', name='Consultas').click()
        page.get_by_role('button', name='Novo registro').click()
        form = page.get_by_role('dialog')
        form.get_by_label('Data Realizacao').fill('2026-11-01T08:30')
        form.get_by_label('CPF Paciente').select_option(cpf)
        form.get_by_label('CPF Profissional').select_option('00000000003')
        form.get_by_label('ID Estabelecimento').select_option(str(establishment))
        form.get_by_label('Especialidade Medica').fill(first_consultation)
        form.get_by_role('button', name='Salvar alterações').click()
        expect(form).to_be_hidden()

        page.reload()
        open_record()
        expect(history).to_contain_text(first_consultation)
        expect(history).to_contain_text('01/11/2026 às 08:30')
        expect(history).to_contain_text('Profissional Simulado')
        expect(history).to_contain_text('Ambulatório de Demonstração')
        expect(page.locator('#patientSummary')).to_contain_text('Atendimentos: 0 registro(s)')

        page.get_by_role('navigation').get_by_role('button', name='Atendimentos').click()
        page.get_by_role('button', name='Novo registro').click()
        expect(form.get_by_label('ID Consulta')).to_have_count(0)
        form.get_by_label('Data Atendimento').fill('2026-11-01T09:30')
        form.get_by_label('CPF Paciente').select_option(cpf)
        form.get_by_label('CPF Profissional Realiza').select_option('00000000003')
        form.get_by_role('button', name='Salvar alterações').click()
        expect(form).to_be_hidden()

        page.reload()
        open_record()
        expect(history).to_contain_text(first_consultation)
        expect(page.locator('#patientSummary')).to_contain_text('Atendimentos: 1 registro(s)')

        # O registro original passa para a quarta página da listagem filtrada no servidor.
        for index in range(30):
            create('consulta', {'cpf_paciente': cpf, 'cpf_profissional': '00000000003',
                                'data_realizacao': '2026-11-02T08:30', 'id_estabelecimento': establishment,
                                'especialidade_medica': f'Consulta fictícia {index + 1}'})
        page.reload()
        open_record()
        expect(history).to_contain_text('Consultas 1–10 de 31.')
        for _ in range(3):
            next_page = history.get_by_role('button', name='Próxima página de consultas')
            next_page.click()
        expect(history).to_contain_text('Consultas 31–31 de 31.')
        expect(history).to_contain_text(first_consultation)
        expect(history.get_by_role('button', name='Próxima página de consultas')).to_be_disabled()

        page.get_by_label('Paciente', exact=True).select_option('00000000002')
        expect(history).to_be_hidden()
        page.get_by_role('button', name='Consultar', exact=True).click()
        expect(history).to_contain_text('Nenhuma consulta registrada')
        expect(history).not_to_contain_text(first_consultation)
        browser.close()
