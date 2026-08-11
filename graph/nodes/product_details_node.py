from graph.state_schema import SessionState
from graph.tools.rag_tools import rag_node 
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI


async def product_details_node(state: SessionState) -> SessionState:
    f"""
    Node to give details about any HairGlow products.
    """
    try:
        user_message = state.message.get("text", "")
        last_product = state.product.get("product_name")
        prompt = f"""
You are a helpful text-processing assistant.

Your task:
Given a user question that may contain a product name, 
return the same question but **with the product name removed**.

Guidelines:
- Remove only the product name if it appears in the text.  
- Keep all other words exactly as they are.  
- Do not add or remove punctuation unnecessarily.  
- If no product name is found, return the question unchanged.  
- Return only the cleaned question, with no explanations.

Now clean the following question:
-------------------------------------------------
{user_message}
"""
        bot_messages = [
    SystemMessage(content="You are a helpful text-processing assistant."),
    HumanMessage(content=prompt)
]
        llm = ChatOpenAI(
    model_name="gpt-4-turbo",
    temperature=0,
    max_tokens=150)

        response = llm.invoke(bot_messages)
        clean_question = response.content.strip()
        clean_question = clean_question + " " +  last_product

       

        
        current_product_name = state.product.get("product_name")
        print(f"diydddderfr{current_product_name}")
        

        # تحديث بيانات المنتج في الـ state
        product = {
            "product_id": None,
            "product_name": current_product_name,
            "product_description": None,
            "category": None,
            "problem_solve": None,
            "price": None,
            "size": None,
            "currency": None,
            "quantity": None
        }
        state.product.update(product)
        print(f"fjfdfdfeefdfdfd{state.product.get('product_name')}")
        # تنفيذ RAG node لجلب الرد النهائي
        final_response = await rag_node(clean_question, state=state)

        # إضافة الرد إلى المحادثة
        state.dialog.append({"role": "assistant", "text": final_response})

    except Exception as e:
        state.dialog.append({
            "role": "assistant",
            "text": f"An internal error occurred: {str(e)}"
        })

    return state
