from sqlalchemy import create_engine, text


DATABASE_URL = "postgresql+psycopg://postgres:admin@localhost:5432/sql"

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    result = conn.execute(text("SELECT * FROM emp"))
    
    rows = result.mappings().all()
    