import json, time, uuid
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.types import Command
from core.graph import app
from .AgentEvaluator import AgentEvaluator

def run_agent(question):
    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
            }
        }
    payload = {
        "messages": [HumanMessage(content=question)]
        }
    
    trajectory = []
    start = time.perf_counter()

    # when there is payload -> some payload to send
    while payload is not None:
        
        next_payload = None
        
        # send the payload to Agent with id in config 
        # Send payload to the graph and receive node updates
        for chunk in app.stream(payload, config, stream_mode="updates"):
            # when there is an need of human input 
            if "__interrupt__" in chunk:
                # resume it 
                next_payload = Command(resume=False)
            else:
                # If the graph is not interrupted
                # Store the names of the executed graph nodes
                trajectory.extend(chunk)
                
        # when there is need to human input to complete that input we are doing all this
        # if we ignore that pending process we may lose it
        # we are sending that remaining payload which was stopped at human input 
        # form here again to while loop
        payload = next_payload

    latency = time.perf_counter() - start
    
    messages = app.get_state(config).values["messages"]
    
    return {
        "answer": messages[-1].text,
        "tools_used": [m.name for m in messages if isinstance(m, ToolMessage)],
        "trajectory": trajectory,
        "latency": latency,
    }

evaluator = AgentEvaluator(run_agent)
path = r"C:\Users\Syed Ameer Baji\Desktop\SpeakDB\Agent\Evaluation\dataset.json"
with open(path) as f:
    evaluator.add_tests(json.load(f))
    
evaluator.run()
evaluator.show_results()
evaluator.show_summary()