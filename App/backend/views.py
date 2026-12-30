from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from langgraph.types import Command
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage, AIMessage
from Agent.tools.helper import get_all_tables_data
from Agent.core.graph import app
import uuid
from fastapi import FastAPI, HTTPException


ap = FastAPI()

ap.add_middleware(
    CORSMiddleware,
    allow_origins=["null", "http://localhost:5500",
                   "http://127.0.0.1:5500"],  # remove "null" before deploying
    allow_methods=["*"],
    allow_headers=["*"],
)
allow_origins = [
    "http://127.0.0.1:5500",
    "http://localhost:5500"
]


@ap.get("/all-tables")
async def get_all_tables():

    return {
        "reponse": get_all_tables_data()
    }


class Approval(BaseModel):
    thread_id: str
    approved: bool


def build_reply(result, thread_id):
    if "__interrupt__" in result:
        info = result["__interrupt__"][0].value
        return {"response": {"approval": {
            "thread_id": thread_id,
            "question": info["question"],
            "query": info["query"],
        }}}
    return {"response": result["messages"][-1].text}


@ap.post("/ask")
async def ask_query(query: str):
    if not query.strip():
        raise HTTPException(status_code=400, detail="Please enter your query")

    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    result = await app.ainvoke({"messages": [HumanMessage(content=query)]}, config=config)
    return build_reply(result, thread_id)


@ap.post("/approve")
async def approve_query(body: Approval):
    config = {"configurable": {"thread_id": body.thread_id}}
    state = await app.aget_state(config)
    if "human_review" not in state.next:
        raise HTTPException(
            status_code=404, detail="No query is waiting for approval")

    result = await app.ainvoke(Command(resume=body.approved), config=config)
    return build_reply(result, body.thread_id)
