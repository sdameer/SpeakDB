import os
import time
import re
import json
    
from langchain_core.messages import (
    AIMessage, HumanMessage, BaseMessage , SystemMessage , ToolMessage
)
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt

from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from langgraph.graph import StateGraph, START, END

from typing import TypedDict, Annotated, Sequence

from Agent.tools.sql_tool import sql_executor
from Agent.tools.helper import get_db_schema, all_tables_data

from Agent.prompts.system_prompts import SQL_PROMPT , ANSWER_PROMPT

import warnings
warnings.filterwarnings('ignore')

from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY = os.getenv('GROQ_API_KEY')
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    approved: bool
    
    
# LLMS
executor_model = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    max_retries=2,
)

model = executor_model.bind_tools(tools=[sql_executor])

explainer_model = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)



def model_call(state: AgentState):
    SCHEMA = all_tables_data()
    response = model.invoke([
        SystemMessage(content=SQL_PROMPT.format(schema=SCHEMA)),
        *state["messages"],
    ])
    return {"messages": [response]}


def answer_node(state: AgentState):
    history = state["messages"]
    question = next(m.content for m in reversed(history) if isinstance(m, HumanMessage))
    # collect every tool result from the latest run
    results = []
    for m in reversed(history):
        if not isinstance(m, ToolMessage):
            break
        results.append(m.content)
    results.reverse()

    combined = "\n".join(f"Result {i}: {r}" for i, r in enumerate(results, 1))    
    response = explainer_model.invoke([
        SystemMessage(content=ANSWER_PROMPT),
        # HumanMessage(content=f"Question: {question}\nResult: {history[-1].content}"),
        HumanMessage(content=f"Question: {question}\n{combined}"),

    ])
    return {"messages": [response]}


# Check SQL Query
def should_continue(state: AgentState):

    last_message = state["messages"][-1]

    if not last_message.tool_calls:  # type:ignore
        return END

    queries = [
        call["args"].get("query", "")
        # " ".join(str(v) for v in call["args"].values())
        for call in last_message.tool_calls  # type:ignore
    ]

    dangerous_words = r"\b(DROP|DELETE|TRUNCATE)\b"
    

    for query in queries:
        # if the query has just update but not the where 
        # this can be really dangerous can update all the rows 
        # so we want to update with only with where
        if (
            re.search(r"\bUPDATE\b", query, re.IGNORECASE) 
            and 
            not re.search(r"\bWHERE\b", query, re.IGNORECASE)):
            return "human_review"

        if re.search(dangerous_words, query, re.IGNORECASE):
            return "human_review"

    return "tools"


# Human In The Loop
def human_review(state: AgentState):

    last_message = state["messages"][-1]

    queries = [
        call["args"].get("query", "")
        for call in last_message.tool_calls
    ]

    sql_query = "\n".join(queries)

    decision = interrupt({
        "message": "Dangerous SQL query detected!",
        "query": sql_query,
        "question": "This query may delete or modify data. Do you want to continue?"
    })

    if decision is True:

        return {
            "approved": True
        }

    return {
        "approved": False,
        "messages": [
            AIMessage(content="Query cancelled. No SQL was executed.")
        ]
    }


# Check Human Approval
def after_human_review(state: AgentState):

    if state["approved"]:
        return "tools"

    return END


def after_tools(state: AgentState):
    failed = [
        m for m in state["messages"]
        if isinstance(m, ToolMessage)
        and (m.status == "error" or str(m.content).startswith("SQL Error"))
    ]
    last = state["messages"][-1]

    if last in failed and len(failed) <= 2:  # limits retries
        return "agent"
    return "answer"

