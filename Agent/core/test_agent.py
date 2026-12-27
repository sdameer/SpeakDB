from .graph import *

user_input = input("Ask your database: ")
while user_input != "q":


    response = app.invoke({
        "messages": [
            HumanMessage(content=user_input)
        ]
    })


    print("\n========== RESULT ==========\n")

    for msg in response["messages"]:

        if isinstance(msg, AIMessage) and msg.content:
            print(msg.content)

    print("\n============================")
    user_input = input("Ask your database: ")
