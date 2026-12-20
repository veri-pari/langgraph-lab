# -*- coding: utf-8 -*-
!pip install -q -U "langchain-core>=1.8.4,<2" "langchain-google-genai>=4.0,<5"

import os
import sys; print(sys.version)

# OPTION 1: Set your actual API key here in the environment variables
# Replace "YOUR_WATSONX_API_KEY" with your actual secret IBM Cloud API key
#os.environ["WATSONX_API_KEY"] = "YOUR_WATSONX_API_KEY"

import langgraph
from langgraph.graph import StateGraph, END


from importlib.metadata import version

print("LangGraph version:", version("langgraph"))
print("Import successful!")


from langgraph.graph import StateGraph
from typing import TypedDict, Optional

# Define the structure of the QA state
class QAState(TypedDict):
    # 'question' stores the user's input question. It can be a string or None if not provided.
    question: Optional[str]

    # 'context' stores relevant context about the guided project, if the question pertains to it.
    # If the question isn't related to the project, this will be None.
    context: Optional[str]

    # 'answer' stores the generated response or answer. It can be None until the answer is generated.
    answer: Optional[str]




qa_state_example = QAState(
    question="What is the purpose of this guided project?",
    context="This project focuses on building a chatbot using Python.",
    answer=None
)

# Print the attributes
for key, value in qa_state_example.items():
    print(f"{key}: {value}")



def input_validation_node(state):
    # Extract the question from the state, and strip any leading or trailing spaces
    question = state.get("question", "").strip()

    # If the question is empty, return an error message indicating invalid input
    if not question:
        return {"valid": False, "error": "Question cannot be empty."}

    # If the question is valid, return valid status
    return {"valid": True}



def validation_router(state):
    if state.get("valid"):
        return "valid"
    else:
        return "invalid"

def error_node(state):
    return {
        "answer": state.get("error", "Invalid question.")
    }

input_validation_node(qa_state_example)
def context_provider_node(state):
    question = state.get("question", "").lower()
    # Check if the question is related to the guided project
    if "langgraph" in question or "guided project" in question:
        context = (
            "This guided project is about using LangGraph, a Python library to design state-based workflows. "
            "LangGraph simplifies building complex applications by connecting modular nodes with conditional edges."
        )
        return {"context": context}
    # If unrelated, set context to null
    return {"context": None}

from langchain_google_genai import ChatGoogleGenerativeAI
from google.colab import userdata
import os

os.environ["GOOGLE_API_KEY"] = userdata.get("GOOGLE_API_KEY")
print("API key loaded successfully!")

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=os.environ.get("GOOGLE_API_KEY")
)



def llm_qa_node(state):
    # Extract the question and context from the state
    question = state.get("question", "")
    context = state.get("context", None)

    # Check for missing context
    if not context:
        return {"answer": "I don't have enough context to answer your question."}

    # Construct the prompt
    prompt = f"Context: {context}\nQuestion: {question}\nAnswer the question based on the provided context."

    try:
        response = llm.invoke(prompt)

        # Handle Gemini response content
        content = response.content

        if isinstance(content, list):
            answer = "\n".join(
                block["text"]
                for block in content
                if isinstance(block, dict) and "text" in block
            ).strip()
        else:
            answer = str(content).strip()

        return {"answer": answer}

    except Exception as e:
        return {"answer": f"An error occurred: {str(e)}"}







qa_workflow = StateGraph(QAState)


qa_workflow.add_node("InputNode", input_validation_node)



qa_workflow.add_node("ContextNode", context_provider_node)

qa_workflow.add_node("QANode", llm_qa_node)

qa_workflow.set_entry_point("InputNode")


##qa_workflow.add_edge("InputNode", "ContextNode")
qa_workflow.add_conditional_edges(
    "InputNode",
    validation_router,
    {
        "valid": "ContextNode",
        "invalid": "ErrorNode"
    }
)
qa_workflow.add_node("ErrorNode", error_node)
qa_workflow.add_edge("ContextNode", "QANode")

qa_workflow.add_edge("ErrorNode", END)
qa_workflow.add_edge("QANode", END)
qa_app = qa_workflow.compile()

print(qa_app.invoke({"question": "What is LangGraph?"}))

print(qa_app.invoke({"question": ""}))



try:
    print(qa_app.invoke({"question": "What is the weather today?"}))
    print(qa_app.invoke({"question": "What is LangGraph?"}))
    print(qa_app.invoke({"question": "What is the best guided project?"}))
except Exception as e:
    print(f"Execution stopped due to error: {e}")
