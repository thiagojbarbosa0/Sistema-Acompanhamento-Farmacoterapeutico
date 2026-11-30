"""Exercita a atualização de um esquema legado em um schema temporário do PostgreSQL."""
from datetime import date, datetime
from uuid import uuid4

from sqlalchemy import create_engine, inspect, insert, select, text
from sqlalchemy.schema import CreateSchema, DropSchema

from app import db
from app.schema import TABLES


def main():
    base_engine = db.engine
    assert base_engine.dialect.name == 'postgresql'
    schema = f'teste_migracao_{uuid4().hex}'
    with base_engine.begin() as conn:
        conn.execute(CreateSchema(schema))
    db.engine = create_engine(base_engine.url, connect_args={'options': f'-c search_path={schema}'})

    try:
        db.initialize()
        consultas, atendimentos = TABLES['consulta'], TABLES['atendimento']
        with db.engine.begin() as conn:
            conn.execute(insert(TABLES['paciente']).values(
                cpf='00000000010', nome_completo='Paciente fictício', data_nascimento=date(1990, 1, 1)))
            conn.execute(insert(TABLES['profissional_saude']).values(
                cpf='00000000011', nome_completo='Profissional simulado',
                numero_registro='TEST-MIG', conselho_registro='CRM'))
            local = conn.execute(insert(TABLES['estabelecimento_saude']).values(
                nome_estabelecimento='Local de teste', tipo_atendimento='privado')
                .returning(TABLES['estabelecimento_saude'].c.id_estabelecimento)).scalar_one()
            conn.execute(insert(consultas).values(
                cpf_paciente='00000000010', cpf_profissional='00000000011', id_estabelecimento=local,
                data_realizacao=datetime(2026, 1, 1, 9)))
            conn.execute(insert(atendimentos).values(
                cpf_paciente='00000000010', cpf_profissional_realiza='00000000011',
                data_atendimento=datetime(2026, 1, 1, 10)))

            # Reconstitui a coluna, a FK e os objetos usados pelo código legado.
            conn.execute(text('ALTER TABLE atendimento ADD COLUMN id_consulta INTEGER '
                              'REFERENCES consulta(id_consulta) ON DELETE RESTRICT'))
            conn.execute(text('UPDATE atendimento SET id_consulta = (SELECT id_consulta FROM consulta)'))
            conn.execute(text("""
              CREATE FUNCTION validar_paciente_consulta_atendimento() RETURNS trigger
              LANGUAGE plpgsql AS $$
              BEGIN
                IF NEW.id_consulta IS NOT NULL AND NOT EXISTS (
                  SELECT 1 FROM consulta
                  WHERE id_consulta = NEW.id_consulta AND cpf_paciente = NEW.cpf_paciente
                ) THEN RAISE EXCEPTION 'Paciente divergente'; END IF;
                RETURN NEW;
              END $$;
            """))
            conn.execute(text("""
              CREATE FUNCTION validar_alteracao_paciente_consulta() RETURNS trigger
              LANGUAGE plpgsql AS $$
              BEGIN
                IF EXISTS (SELECT 1 FROM atendimento
                           WHERE id_consulta = NEW.id_consulta AND cpf_paciente <> NEW.cpf_paciente)
                THEN RAISE EXCEPTION 'Paciente divergente'; END IF;
                RETURN NEW;
              END $$;
            """))
            conn.execute(text('CREATE TRIGGER trg_consulta_atendimento BEFORE INSERT OR UPDATE '
                              'ON atendimento FOR EACH ROW '
                              'EXECUTE FUNCTION validar_paciente_consulta_atendimento()'))
            conn.execute(text('CREATE TRIGGER trg_alteracao_paciente_consulta BEFORE UPDATE OF cpf_paciente '
                              'ON consulta FOR EACH ROW EXECUTE FUNCTION validar_alteracao_paciente_consulta()'))
            consulta_before = conn.execute(select(consultas)).one()
            atendimento_before = conn.execute(select(atendimentos)).one()
            assert conn.execute(text('SELECT id_consulta FROM atendimento')).scalar_one() == consulta_before.id_consulta

        for _ in range(2):
            db.initialize()
            with db.engine.connect() as conn:
                assert conn.execute(select(consultas)).one() == consulta_before
                assert conn.execute(select(atendimentos)).one() == atendimento_before
                inspector = inspect(conn)
                assert 'id_consulta' not in {c['name'] for c in inspector.get_columns('atendimento')}
                assert not any(fk['referred_table'] == 'consulta' for fk in inspector.get_foreign_keys('atendimento'))
                assert conn.execute(text("""
                    SELECT count(*) FROM pg_trigger
                    WHERE tgrelid IN ('consulta'::regclass, 'atendimento'::regclass)
                      AND tgname IN ('trg_consulta_atendimento', 'trg_alteracao_paciente_consulta')
                """)).scalar_one() == 0
                for fn in ('validar_paciente_consulta_atendimento', 'validar_alteracao_paciente_consulta'):
                    assert conn.execute(text('SELECT to_regprocedure(:fn)'), {'fn': f'{fn}()'}).scalar_one() is None

        print('Migração PostgreSQL: dados preservados e segunda execução bem-sucedida.')
    finally:
        db.engine.dispose()
        db.engine = base_engine
        with base_engine.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))


if __name__ == '__main__':
    main()
