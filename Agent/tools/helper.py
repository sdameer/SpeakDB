import os
import time

from sqlalchemy import inspect
from sqlalchemy import create_engine, text

from dotenv import load_dotenv
load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')

engine = create_engine(url=DATABASE_URL)  #type:ignore

def get_db_schema(engine):
    inspector = inspect(engine)
    return {
        table: {
            "columns": inspector.get_columns(table),
            "primary_key": inspector.get_pk_constraint(table)["constrained_columns"],
            "foreign_keys": inspector.get_foreign_keys(table),
        }
        for table in inspector.get_table_names()
    }

def all_tables_data() -> str:
    lines = []
    for table, info in get_db_schema(engine).items():
        lines.append(f"\nTable: {table}")

        for col in info["columns"]:
            pk = " PRIMARY KEY" if col["name"] in info["primary_key"] else ""
            lines.append(f"  - {col['name']} ({col['type']}){pk}")

        for fk in info["foreign_keys"]:
            cols = ", ".join(fk["constrained_columns"])
            ref_cols = ", ".join(fk["referred_columns"])
            lines.append(f"  FOREIGN KEY ({cols}) -> {fk['referred_table']}({ref_cols})")

    return "\n".join(lines)

def get_all_tables_data():
    data = {}

    for table in get_db_schema(engine):

        with engine.connect() as conn:
            result = conn.execute(text(f'SELECT * FROM "{table}"'))

            data[table] = [
                dict(row._mapping)
                for row in result.fetchall()
            ]

    return data

if __name__ == "__main__":
    data = all_tables_data()    
    print(f"DATABASE : {DATABASE_URL.split("/")[-1]}\n{data}")
    
    
    
    """
    {
    "response": {
        "users": [
            {
                "id": 1,
                "name": "Ameer",
                "email": "ameer@gmail.com"
            }
        ],
        "products": [
            {
                "id": 1,
                "name": "Laptop",
                "price": 50000
            }
        ],
        "orders": [],
        "categories": [],
        "order_items": []
    }
}
    """
    