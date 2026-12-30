from langchain_core.tools import tool 
from sqlalchemy import text
from .helper import engine

@tool
def sql_executor(query: str):
    """Execute SQL queries and return the results."""
    
    # if query.strip().lower().startswith(("delete", "drop", "truncate", "update", "insert", "alter")):
    #     return "Only SELECT queries are allowed."

    try:
        with engine.begin() as conn:

            result = conn.execute(text(query))

            if result.returns_rows:
            # row -> (1,'sam','NYC')
            # row._mapping -> {'id':1 , 'name':'sam' ,'city':'NYC'}
            # final convert to python dict 
                return [dict(row._mapping) for row in result]

            
            # this part of the code executes the SQL queries but has issues with the delete query 
            # this does not return anythign so raise an error
            # so we are returning this 
            return {
                "message": "Query executed successfully.",
                "rows_affected": result.rowcount
            }

    except Exception as e:
        return f"SQL Error: {str(e)}"
