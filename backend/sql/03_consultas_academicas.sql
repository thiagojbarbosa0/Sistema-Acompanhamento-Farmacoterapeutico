-- Consultas do projeto de Banco de Dados (etapa 4), usando nomes do esquema físico.
-- Alguns SELECTs coincidem com os endpoints em app/main.py.

-- Q1: Evolução cronológica das medições de um paciente.
SELECT m.id_medicao, t.nome_tipo AS parametro, m.valor, t.unidade_medida,
       m.data_hora, m.id_agendamento
FROM medicao_clinica m JOIN tipo_parametro t ON t.id_tipo_parametro = m.id_tipo_parametro
WHERE m.cpf_paciente = '00000000001'
ORDER BY m.data_hora DESC;

-- Q2: Valores fora da referência configurada, via JOIN triplo.
SELECT p.nome_completo, t.nome_tipo, m.valor, t.valor_ref_min, t.valor_ref_max, m.data_hora
FROM medicao_clinica m
JOIN paciente p ON p.cpf = m.cpf_paciente
JOIN tipo_parametro t ON t.id_tipo_parametro = m.id_tipo_parametro
WHERE (t.valor_ref_min IS NOT NULL AND m.valor < t.valor_ref_min)
   OR (t.valor_ref_max IS NOT NULL AND m.valor > t.valor_ref_max)
ORDER BY m.data_hora DESC;

-- Q3: Medicamentos em uso (recorte temporal de dois períodos).
SELECT p.nome_completo, med.nome_medicamento, u.dose_prescrita, u.frequencia_uso, u.data_inicio
FROM uso_medicamento u
JOIN medicamento med ON med.id_medicamento = u.id_medicamento
JOIN paciente p ON p.cpf = u.cpf_paciente
WHERE u.data_inicio <= CURRENT_DATE
  AND (u.data_termino_prevista IS NULL OR u.data_termino_prevista >= CURRENT_DATE)
  AND u.data_termino_efetiva IS NULL; -- registro com término efetivo é encerrado

-- Q4: Agendamentos com paciente, profissional e tipo de parâmetro a aferir.
SELECT a.id_agendamento, a.data_prevista, a.horario_previsto,
       p.nome_completo AS paciente, prof.nome_completo AS profissional, t.nome_tipo
FROM agendamento_medicao a
JOIN paciente p ON p.cpf = a.cpf_paciente
JOIN profissional_saude prof ON prof.cpf = a.cpf_profissional
LEFT JOIN agendamento_parametro ap ON ap.id_agendamento = a.id_agendamento
LEFT JOIN tipo_parametro t ON t.id_tipo_parametro = ap.id_tipo_parametro
WHERE a.status = 'pendente'
ORDER BY a.data_prevista, a.horario_previsto;

-- Q5: Quantidade de consultas por estabelecimento (inclui locais sem consultas).
SELECT e.nome_estabelecimento, COUNT(c.id_consulta) AS numero_consultas
FROM estabelecimento_saude e
LEFT JOIN consulta c ON c.id_estabelecimento = e.id_estabelecimento
GROUP BY e.id_estabelecimento, e.nome_estabelecimento
ORDER BY numero_consultas DESC;

-- Q6: Condições de saúde por paciente; recorrências separadas por data.
SELECT p.nome_completo, cs.nome_condicao, cs.tipo_condicao, pc.data_inicio
FROM paciente_condicao pc
JOIN paciente p ON p.cpf = pc.cpf_paciente
JOIN condicao_saude cs ON cs.id_condicao = pc.id_condicao
ORDER BY p.nome_completo, pc.data_inicio DESC;

-- Q7: Atendimentos realizados por estagiários e seus supervisores.
SELECT a.id_atendimento,p.nome_completo AS paciente,
       e.nome_completo AS estagiario,prof.nome_completo AS supervisor,
       a.data_atendimento
FROM atendimento a
JOIN paciente p ON p.cpf = a.cpf_paciente
JOIN estagiario e ON e.cpf = a.cpf_estagiario
JOIN profissional_saude prof ON prof.cpf = a.cpf_profissional_supervisiona;

-- Q8: Pacientes com número de tratamentos registrados (inclusive zero).
SELECT p.cpf,p.nome_completo,COUNT(u.id_uso) AS episodios_tratamento
FROM paciente p
LEFT JOIN uso_medicamento u ON u.cpf_paciente = p.cpf
GROUP BY p.cpf,p.nome_completo
ORDER BY episodios_tratamento DESC;
