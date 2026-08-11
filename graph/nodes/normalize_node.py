from graph.state_schema import SessionState
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate


async def normalize_text_node(state: SessionState) -> SessionState:
    """
    🔤 Node to normalize and correct user text before processing.
    - Fixes typos, spelling errors, and inconsistent formatting.
    - Keeps the original meaning unchanged.
    """
    try:
        user_message = state.message.get("text", "")
        if not user_message:
            state.message["text"] = ""
            return state
        
        # إعداد نموذج الـ LLM
        llm = ChatOpenAI(
            model_name="gpt-3.5-turbo",
            temperature=0,
        )

        # البرومبت
        template = """
        You are a text normalizer and spell corrector.
        Your task is to correct any spelling, grammar, or formatting mistakes 
        in the user's message while keeping the same meaning.
        Do NOT translate or change the intent.

        Example:
        Input: "i wnt to by har glow spra"
        Output: "I want to buy HairGlow spray"

        Input: {user_message}
        Output:
        """

        prompt = PromptTemplate(
            input_variables=["user_message"],
            template=template
        )

        # طلب التصحيح
        response = llm.invoke(prompt.format(user_message=user_message))
        normalized_text = response.content.strip()

        # تحديث النص المصحح في الحالة
   
        state.message["text"] = normalized_text  # نحدث النص الرئيسي ليستعمل بالخطوات التالية

        # ممكن نضيف سجل للحوار
        state.dialog.append({
            "role": "system",
            "text": f"(Normalized Input): {normalized_text}"
        })

    except Exception as e:
        state.message["text"] = state.message.get("text", "")
        state.dialog.append({
            "role": "system",
            "text": f"Normalization failed: {str(e)}"
        })

    return state
