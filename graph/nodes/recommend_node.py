from graph.state_schema import SessionState
from graph.tools.rag_tools import rag_node
from datetime import datetime
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
async def recommend_product_node(state: SessionState) -> SessionState:
    """
    Node to recommend HairGlow products based on user intent and problem.
    """
    try:
        user_message = state.message.get("text", "")
        
        final_response = await rag_node(user_message,state=state)
        print(f"ugdswwwwww{final_response}")
        # أضف الرد إلى الـ dialog
        state.dialog.append({"role": "assistant", "text": final_response})

        bot_prompt = f"""
You are an information extraction assistant.  
Given the following recommendation text, extract **only the product name** mentioned in it.

Instructions:
- Return **only the product name** as plain text, without any explanation or extra words.  
- If multiple products are mentioned, return them as a comma-separated list.  
- If no clear product name appears, return "None".  

Examples:
Input:  "We highly recommend the new iPhone 15 Pro for its improved camera and battery life."
Output: iPhone 15 Pro

Input:  "Our top picks this season are the Dyson V12 vacuum and Samsung Galaxy Buds2."
Output: Dyson V12, Samsung Galaxy Buds2

Now extract the product name(s) from the following text:
--------------------------------------------------------
{final_response}
--------------------------------------------------------
"""
        bot_messages = [
    SystemMessage(content="You are an information extraction assistant"),
    HumanMessage(content=bot_prompt)
]
        llm = ChatOpenAI(
    model_name="gpt-4-turbo",
    temperature=0,
    max_tokens=150
)

        pot_response = llm.invoke(bot_messages)
        promet_result_text = pot_response.content.strip()
       
        print(f"promoo4o4oxt{promet_result_text}")
        product = {
        "product_id": None,
        "product_name":promet_result_text,
        "product_description": None,
        "category":None,
        "problem_solve":None,
        "price":None,
        "size":None,
        "currency": None,
        "quantity":None
        }

        state.product.update(product)
       

    except Exception as e:
        state.dialog.append({"role": "assistant", "text": f"An internal error occurred: {str(e)}"})

   

    return state
