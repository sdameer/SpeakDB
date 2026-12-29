
from .main import *


graph = StateGraph(AgentState)

graph.add_node("agent", model_call)

graph.add_node("tools", ToolNode(tools=[sql_executor]))

graph.add_node("answer", answer_node)   

graph.add_node("human_review", human_review)

# Start -> Agent
graph.add_edge(START ,"agent")

# Agent -> Tools OR Human Review OR End
graph.add_conditional_edges(
    "agent",
    should_continue,
    {
        "tools": "tools",
        "human_review": "human_review",
        END: END
    }
)
graph.add_conditional_edges("tools", after_tools, ["agent", "answer"])


# Human Review -> Tools OR End
graph.add_conditional_edges(
    "human_review",
    after_human_review,
    {
        "tools": "tools",
        END: END
    }
)


graph.add_edge("tools", "answer")
graph.add_edge("answer", END)

memory = MemorySaver()

app = graph.compile(checkpointer=memory)

