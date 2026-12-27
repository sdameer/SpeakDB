import os
import time

from langchain_core.messages import (AIMessage, HumanMessage,BaseMessage)
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq

from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from langgraph.graph import StateGraph, START, END

from typing import TypedDict, Annotated, Sequence

from tools.sql_tool import sql_executor
from tools.helper import get_db_schema , all_tables_data

from prompts.system_prompts import main_prompt

import warnings
warnings.filterwarnings('ignore')

from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY = os.getenv('GROQ_API_KEY')

# LLM
# model = ChatGroq(
#     model="openai/gpt-oss-120b",
#     temperature=0
# )

model = ChatOllama(
    model="llama3.2:1b",
    temperature=0,
    num_ctx=2048,
    num_predict=256,
    keep_alive="2m"
)



class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]


def model_call(state: AgentState):

    all_tables = all_tables_data()

    messages = main_prompt.invoke({
        "tables": all_tables
    }).messages + list(state["messages"])  #type:ignore

    response = model.invoke(messages)

    return {
        "messages": [response]
    }




def should_continue(state: AgentState):

    last_message = state["messages"][-1]

    if last_message.tool_calls:  #type:ignore
        return "tools"

    return END
