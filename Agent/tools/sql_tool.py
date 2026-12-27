from langchain_core.tools import tool 
from sqlalchemy import text
from .helper import engine


@tool
def sql_executor(query: str):
    """Execute a SQL SELECT query and return the results."""

    if query.strip().lower().startswith(("delete", "drop", "truncate", "update", "insert", "alter")):
        return "Only SELECT queries are allowed."

    try:
        with engine.connect() as conn:
            result = conn.execute(text(query))
            
            # row -> (1,'sam','NYC')
            # row._mapping -> {'id':1 , 'name':'sam' ,'city':'NYC'}
            # final convert to python dict 
            return [dict(row._mapping) for row in result]

    except Exception as e:
        return f"SQL Error: {str(e)}"

