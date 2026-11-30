import os
from pathlib import Path
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker
from .schema import metadata

database_url = os.environ.get('DATABASE_URL')
if database_url:
    url = database_url
elif os.environ.get('DB_HOST'):
    # URL.create safely handles passwords containing @, /, :, or other reserved characters.
    url = URL.create('postgresql+psycopg',
        username=os.environ.get('POSTGRES_USER', 'grupo3'),
        password=os.environ.get('POSTGRES_PASSWORD', ''),
        host=os.environ['DB_HOST'],
        port=int(os.environ.get('DB_PORT', '5432')),
        database=os.environ.get('POSTGRES_DB', 'farmacoterapia'))
else:
    # Do not silently start an unrelated SQLite database in a real deployment.
    # Tests may set DATABASE_URL=sqlite:///..., but a normal installation requires PostgreSQL.
    raise RuntimeError('Banco não configurado: defina DATABASE_URL ou DB_HOST/POSTGRES_* (PostgreSQL).')

is_sqlite = str(url).startswith('sqlite')
connect_args = {'check_same_thread': False} if is_sqlite else {}
engine = create_engine(url, pool_pre_ping=True, connect_args=connect_args)

if is_sqlite:
    @event.listens_for(engine, 'connect')
    def enable_sqlite_fk(dbapi_connection, _):
        dbapi_connection.execute('PRAGMA foreign_keys=ON')

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def initialize():
    with engine.begin() as conn:
        postgres = conn.dialect.name == 'postgresql'
        if postgres:
            # Serializa a criação do esquema e a migração entre processos da aplicação.
            conn.execute(text("SELECT pg_advisory_xact_lock(1741835631, 1)"))
        metadata.create_all(conn)
        if postgres:
            sql_dir = Path(__file__).resolve().parent.parent / 'sql'
            migration = sql_dir / '04_desvincular_consulta_atendimento.sql'
            conn.execute(text(migration.read_text(encoding='utf-8')))

            sql = (sql_dir / '02_integrity.sql').read_text(encoding='utf-8')
            for statement in sql.split('-- STATEMENT --'):
                executable = '\n'.join(line for line in statement.splitlines()
                                       if not line.lstrip().startswith('--')).strip()
                if executable:
                    # SQLAlchemy compila %% do PL/pgSQL para o paramstyle do psycopg.
                    conn.execute(text(executable))
