from sqlalchemy import text
from app.database import SessionLocal

db = SessionLocal()
try:
    tables = db.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")).fetchall()
    table_names = [t[0] for t in tables]
    print('Tables:', table_names)

    if 'alembic_version' in table_names:
        version = db.execute(text('SELECT * FROM alembic_version')).fetchall()
        print('Alembic version:', version)
    else:
        print('No alembic_version table - fresh alembic setup needed')
finally:
    db.close()
