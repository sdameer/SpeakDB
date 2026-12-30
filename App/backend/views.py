from fastapi import FastAPI, HTTPException

import uuid
from Agent.core.graph import app
from Agent.tools.helper import get_all_tables_data
from langchain_core.messages import HumanMessage, AIMessage

ap = FastAPI()

@ap.get("/all-tables")
async def get_all_tables():
    
    return {
        "reponse" : get_all_tables_data()
    }
    

@ap.post("/ask")
async def ask_query(query: str):
    if not query:
        raise HTTPException(status_code=404, detail="Please enter your query")

    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
        }

    }

    response = await app.ainvoke({"messages": [HumanMessage(content=query)]},  # type: ignore
                                  config=config   # type: ignore
                                  )

    output = ""
    for msg in response["messages"]:
        if isinstance(msg, AIMessage) and msg.content:
            output = msg.content

    return {
        "response": output
    }
