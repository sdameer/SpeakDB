from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fastapi import FastAPI, HTTPException
import uuid
from Agent.core.graph import app
from Agent.tools.helper import get_all_tables_data
from langchain_core.messages import HumanMessage, AIMessage
from fastapi.middleware.cors import CORSMiddleware

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

ap = FastAPI()

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

ap.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)

ap.add_middleware(
    CORSMiddleware,
    allow_origins=["null", "http://localhost:5500", "http://127.0.0.1:5500","http://localhost:8000", "http://127.0.0.1:8000"],  # remove "null" before deploying
    allow_methods=["*"],
    allow_headers=["*"],
)
allow_origins=[
    "http://127.0.0.1:5500",
    "http://localhost:5500"
]

@ap.get("/all-tables")
async def get_all_tables():
    
    return {
        "response" : get_all_tables_data()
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
    # DROP, DELETE and TRUNCATE pause for approval, so refuse them in the demo
    if "__interrupt__" in response:
        return {"response": "DROP, DELETE and TRUNCATE are disabled in this demo."}


    output = ""
    for msg in response["messages"]:
        if isinstance(msg, AIMessage) and msg.content:
            output = msg.content

    return {
        "response": output
    }


@ap.get("/")
async def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@ap.get("/app")
async def app_page():
    return FileResponse(FRONTEND_DIR / "app.html")
