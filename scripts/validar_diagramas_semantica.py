#!/usr/bin/env python3
"""Valida os dois XMLs draw.io reconstruídos a partir do esquema relacional.
Esta verificação é semântica; a revisão visual final ainda deve ocorrer no diagrams.net.
"""
from pathlib import Path
from xml.etree import ElementTree as ET
import re, html, sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.schema import TABLES


def caption(cell):
    return re.sub(r'<[^>]+>', '', html.unescape(cell.get('value',''))).strip()


def number(cell):
    return int(cell.get('id').split('-')[-1])


def graph(path):
    root = ET.parse(path).getroot()
    assert root.tag == 'mxfile' and len(root.findall('diagram')) == 1, 'Esperava uma página original'
    cells = root.findall('.//mxCell')
    ids = [c.get('id') for c in cells]
    assert len(ids) == len(set(ids)), 'IDs de células duplicados'
    vertices = {c.get('id'):c for c in cells if c.get('vertex') == '1'}
    edges = [c for c in cells if c.get('edge') == '1']
    for e in edges:
        assert e.get('source') in vertices and e.get('target') in vertices, e.get('id')
    return vertices, edges


def check_eer():
    vertices,edges=graph(ROOT/'diagramas/EER_FINAL.drawio.xml')
    values=[c.get('value','') for c in vertices.values()]
    assert values.count('<u>CPF</u>') == 3, 'Apenas paciente, profissional e estagiário usam CPF como chave natural'
    assert not any(re.search(r'(?i)<u>id_(?:paciente|profissional|estagiario)</u>',v) for v in values)
    assert {'PACIENTE','PROFISSIONAL_SAUDE','ESTAGIARIO','MEDICAMENTO','MEDICAO_CLINICA','CONSULTA'} <= set(values)
    assert any(c.get('value') == 'Utiliza' and 'rhombus' in c.get('style','') for c in vertices.values())
    assert sum('rhombus' in c.get('style','') for c in vertices.values()) >= 20
    by_value={caption(c):c for c in vertices.values()}
    neighbors = {cell_id: set() for cell_id in vertices}
    for edge in edges:
        source, target = edge.get('source'), edge.get('target')
        neighbors[source].add(target)
        neighbors[target].add(source)
    consultation = by_value['CONSULTA'].get('id')
    encounter = by_value['ATENDIMENTO'].get('id')
    assert encounter not in neighbors[consultation]
    assert not (neighbors[consultation] & neighbors[encounter]), 'Vínculo CONSULTA–ATENDIMENTO no EER'
    # Contato de emergência: entidade fraca (retângulo duplo) + relacionamento identificador (losango duplo)
    contato,ident=by_value['CONTATO_EMERGENCIA'],by_value['Contato de']
    assert 'double=1' in contato.get('style','') and 'double=1' in ident.get('style','') and 'rhombus' in ident.get('style','')
    def link(a,b):
        return next(e for e in edges if {e.get('source'),e.get('target')}=={a.get('id'),b.get('id')})
    for relationship, event, owner in (
        ('Realiza', 'CONSULTA', 'PACIENTE'),
        ('Responsável', 'CONSULTA', 'PROFISSIONAL_SAUDE'),
        ('Ocorre em', 'CONSULTA', 'ESTABELECIMENTO_SAUDE'),
        ('Recebe', 'ATENDIMENTO', 'PACIENTE'),
    ):
        assert 'shape=link' in link(by_value[relationship], by_value[event]).get('style', '')
        assert 'shape=link' not in link(by_value[relationship], by_value[owner]).get('style', '')
    assert 'shape=link' in link(ident,contato).get('style',''), 'Participação total da entidade fraca'
    assert 'shape=link' not in link(ident,by_value['PACIENTE']).get('style','')
    assert 'contato_emergencia' not in by_value, 'Contato não pode mais ser atributo composto'
    # "Tem" e "Utiliza" como entidades associativas (retângulo em volta do losango)
    def boxed(name):
        r=by_value[name]; x,y,w,h=(float(r.find('mxGeometry').get(k)) for k in ('x','y','width','height'))
        return any('rhombus' not in c.get('style','') and not caption(c) and c.get('id')!=r.get('id') and
                   float(c.find('mxGeometry').get('x'))<=x and float(c.find('mxGeometry').get('y'))<=y and
                   float(c.find('mxGeometry').get('x'))+float(c.find('mxGeometry').get('width'))>=x+w
                   for c in vertices.values())
    assert boxed('Tem') and boxed('Utiliza')
    assert any('underline dashed' in c.get('value','') and caption(c)=='data_inicio' for c in vertices.values())
    # Participação total do agendamento em "Contém" e especialização definida por atributo
    assert 'shape=link' in link(by_value['AGENDAMENTO_MEDICAO'],by_value['Contém']).get('style','')
    assert link(by_value['PROFISSIONAL_SAUDE'],by_value['d']).get('value')=='conselho_registro'
    print(f'EER: {len(vertices)} vértices, {len(edges)} arestas; CPF nas três entidades de pessoas; notação Chen preservada.')


def check_relational():
    vertices,edges=graph(ROOT/'diagramas/RELACIONAL_FINAL.drawio.xml')
    titles=sorted([v for v in vertices.values() if 'text;' in v.get('style','') and caption(v).lower() in TABLES],key=number)
    assert len(titles) == len(TABLES) == 20
    owner={}; group={}
    for i,t in enumerate(titles):
        name=caption(t).lower()
        upper=number(titles[i+1]) if i+1<len(titles) else 100000
        members=[v for v in vertices.values() if number(t)<number(v)<upper]
        group[name]=members
        for v in members: owner[v.get('id')]=name
        actual=[caption(v).lower() for v in members if caption(v)]
        expected=[c.name for c in TABLES[name].c]
        assert len(actual)==len(expected) and set(actual)==set(expected), ('Campos diferentes',name,actual,expected)
        unders=[caption(v).lower() for v in members if '<u>' in v.get('value','')]
        pk=[c.name for c in TABLES[name].primary_key.columns]
        assert len(unders)==len(pk) and set(unders)==set(pk),('PK inválida',name,unders,pk)
    expected={
        (t.name,col.name,fk.column.table.name,fk.column.name)
        for t in TABLES.values() for col in t.c for fk in col.foreign_keys
    }
    actual=[]
    for e in edges:
        source,target=e.get('source'),e.get('target')
        assert source in owner and target in owner
        actual.append((owner[source],caption(vertices[source]).lower(),owner[target],caption(vertices[target]).lower()))
    assert len(actual)==len(set(actual)), 'Setas FK repetidas'
    assert set(actual)==expected, ('FKs faltantes',expected-set(actual),'FKs extras',set(actual)-expected)
    print(f'Relacional: {len(titles)} relações, PKs e atributos conferidos, {len(actual)} setas FK coerentes com SQLAlchemy.')

if __name__=='__main__':
    check_eer()
    check_relational()
