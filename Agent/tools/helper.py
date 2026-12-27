import os
import time

from sqlalchemy import inspect
from sqlalchemy import create_engine, text

from dotenv import load_dotenv
load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')

engine = create_engine(url=DATABASE_URL)  #type:ignore


def get_db_schema(engine):
    """
    Gets all the tables form the current database
    and provides a detailed schema of each time
    and return the only necessary schema 
    """
    
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    schema_info = {}
    for table_name in tables:
        columns = inspector.get_columns(table_name)
        # return a detailed dictionary of each table data 

        # getting only necessary columns
        schema_info[table_name] = [
            {
                "column_name": col["name"],
                "data_type": str(col["type"]),
                "nullable": col["nullable"]
            }
            for col in columns
        ]

    return schema_info

def all_tables_data() -> str:
    """
    Gets the complete table data
    processes into a proper text : str format
    helps LLM to easily understand the Table Schema
    so that i can write good queries    
    """
    
    schema = get_db_schema(engine)

    table_data = ""

    for table, cols in schema.items():
        table_data += f"\nTable: {table}\n"
        for col in cols:
            table_data += f"  - {col['column_name']} ({col['data_type']})\n"

    return table_data

