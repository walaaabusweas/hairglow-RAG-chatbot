from graph.state_schema import SessionState
from graph.tools.rag_tools import rag_node
from datetime import datetime
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

async def delivery_node(state: SessionState) -> SessionState:
    """
    Node that retrieves and responds with delivery cost 
    and estimated delivery time according to the user's city or region.
    """

    try:
        # نص المستخدم
        user_message = state.message.get("text", "").strip()
        last_city = state.delivery.get("city_name") or ""

        # 🧹 إزالة اسم المدينة من النص إن وُجد
        prompt = f"""
You are a helpful text-processing assistant.

Your task:
Given a user question that may contain a city name,
return the same question but **with the city name removed**.

Guidelines:
- Remove only the city name if it appears in the text.  
- Keep all other words exactly as they are.  
- If no city name is found, return the question unchanged.  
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
            max_tokens=150
        )

        response = llm.invoke(bot_messages)
        clean_question = (response.content or "").strip()

        # 🏙️ أضف اسم المدينة (إن وجد)
        clean_question = f"{clean_question} {last_city}".strip()

        # حفظ بيانات المدينة الحالية في state
        city = {
            "city_name": last_city,
            "price": None,
            "time": None,
        }
        state.delivery.update(city)

        print(f"[DEBUG] City used for delivery: {clean_question}")

        # 🧠 تنفيذ RAG node لجلب الرد النهائي
        final_response = await rag_node(clean_question, state=state)

        # 📩 إضافة الرد إلى المحادثة
        state.dialog.append({"role": "assistant", "text": final_response})

    except Exception as e:
        state.dialog.append({
            "role": "assistant",
            "text": f"An internal error occurred: {str(e)}"
        })

    return state