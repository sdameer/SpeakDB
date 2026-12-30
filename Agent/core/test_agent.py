from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import uuid
from core.graph import app
from langgraph.types import Command
from langchain_core.messages import HumanMessage, AIMessage



config = {
    "configurable": {
        "thread_id": str(uuid.uuid4())
    }
}


# User Input
user_input = input("Ask your database: ")


# Run Agent
response = app.invoke({
        "messages": [HumanMessage(content=user_input)]
    },
    config=config
)


# Human In The Loop
if "__interrupt__" in response:

    interrupt_data = response["__interrupt__"][0].value

    print("\n", interrupt_data["message"])
    print("\nSQL Query:", interrupt_data["query"])
    print("\n", interrupt_data["question"])

    answer = input("\nApprove? (yes/no): ")

    approved = answer.strip().lower() in ["yes", "y"]

    # Resume Graph
    response = app.invoke(
        Command(resume=approved),
        config=config
    )


# Print Final Output
print("\n========== RESULT ==========\n")

for msg in response["messages"]:

    if isinstance(msg, AIMessage) and msg.content:
        print(msg.content)

print("\n============================")
