from .main import * 


graph = StateGraph(AgentState)

graph.add_node("agent", model_call)

graph.add_node("tools", ToolNode(tools=[sql_executor]))

# Start -> Agent
graph.add_edge(START, "agent")

# Agent -> Tools OR End
graph.add_conditional_edges(
    "agent",
    should_continue,
    {
        "tools": "tools",
        END: END
    }
)

# Tools -> Agent
graph.add_edge("tools", "agent")


app = graph.compile()
