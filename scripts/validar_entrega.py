#!/usr/bin/env python3
"""Gate local da entrega final: arquivos obrigatórios, esquema, SQL e diagramas."""
from pathlib import Path
import re,sys,subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.schema import TABLES
from validar_diagramas_semantica import check_eer,check_relational

files=[
    'README.md','docker-compose.yml','.env.example','nginx.conf',
    'backend/Dockerfile','backend/README.md','backend/requirements.txt',
    'backend/app/db.py','backend/app/schema.py','backend/app/main.py',
    'backend/app/seed_demo.py','backend/app/check_postgres.py',
    'backend/sql/01_schema_postgres.sql','backend/sql/02_integrity.sql',
    'backend/sql/03_consultas_academicas.sql','backend/sql/04_desvincular_consulta_atendimento.sql',
    'backend/examples/requisicoes.http',
    'frontend/README.md','frontend/index.html','frontend/app.js','frontend/styles.css',
    'diagramas/EER_FINAL.drawio.xml','diagramas/RELACIONAL_FINAL.drawio.xml',
    'relatorios/ETAPA_1_MODELO_EER_FINAL.pdf',
    'relatorios/ETAPA_2_MAPEAMENTO_RELACIONAL_FINAL.pdf',
    'relatorios/ETAPA_3_BACKEND_BANCO_FINAL.pdf',
    'relatorios/ETAPA_4_FRONTEND_CONSULTAS_FINAL.pdf',
]
missing=[f for f in files if not (ROOT/f).is_file()]
assert not missing, f'Entregáveis ausentes: {missing}'
assert len(TABLES)==20
assert all(t.primary_key for t in TABLES.values())
for name in ('paciente','profissional_saude','estagiario'):
    assert [c.name for c in TABLES[name].primary_key.columns]==['cpf']
    assert 'id_'+ ('paciente' if name=='paciente' else 'profissional' if name=='profissional_saude' else 'estagiario') not in TABLES[name].c
assert [c.name for c in TABLES['contato_emergencia'].primary_key.columns]==['cpf_paciente']
assert {c.name for c in TABLES['agendamento_parametro'].primary_key.columns}=={'id_agendamento','id_tipo_parametro'}
assert {c.name for c in TABLES['paciente_condicao'].primary_key.columns}=={'cpf_paciente','id_condicao','data_inicio'}
assert all(list(TABLES[n].primary_key.columns)[0].name=='cpf_profissional' for n in ('medico','farmaceutico','enfermeiro'))
constraints=sum(len(t.foreign_key_constraints) for t in TABLES.values())
assert constraints==28, constraints
for name, other in (('consulta', 'atendimento'), ('atendimento', 'consulta')):
    assert all(fk.column.table.name != other for fk in TABLES[name].foreign_keys)
assert 'id_consulta' not in TABLES['atendimento'].c
sql=(ROOT/'backend/sql/01_schema_postgres.sql').read_text(encoding='utf-8')
assert len(re.findall(r'CREATE TABLE\s+\w+\s*\(',sql))==20
assert len(re.findall(r'\bPRIMARY KEY\s*\(',sql))==20
assert len(re.findall(r'\bFOREIGN KEY\s*\(',sql))==constraints
for name, other in (('consulta', 'atendimento'), ('atendimento', 'consulta')):
    ddl = re.search(rf'CREATE TABLE {name} \((.*?)\n\);', sql, re.S).group(1)
    assert f'REFERENCES {other} ' not in ddl
    assert name != 'atendimento' or not re.search(r'\bid_consulta\b', ddl)
assert not re.search(r'\bid_paciente\b|\bid_profissional\b|\bid_estagiario\b|\bid_contato\b',sql)
check_eer();check_relational()
for n in (1,2,3,4):
    pdf=next((ROOT/'relatorios').glob(f'ETAPA_{n}_*_FINAL.pdf'))
    assert pdf.read_bytes().startswith(b'%PDF'), pdf
print(f'Entrega: {len(files)} caminhos obrigatórios, 20 tabelas, {constraints} restrições FK, 4 PDFs e 2 diagramas validados.')
