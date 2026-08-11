

import asyncio
import datetime
import json

# استيراد ملفات المشروع الخاصة بك
from graph.graph_definition import main_graph
from graph.state_schema import SessionState
from graph.session_manager import save_session, load_session

# استيراد مكتبات LangChain (التنسيق المتوافق مع 0.2+)
from langchain_community.vectorstores import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import PromptTemplate

# تصحيح مسارات الـ Chains والـ Splitters والـ Document

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# استيراد الـ Retriever
from langchain_core.utils.pydantic import BaseModel
# السطر الصحيح لنسخة 0.3
from langchain.retrievers.self_query.base import SelfQueryRetriever

async def start_session() -> SessionState:
    print("🤖 Telecom AI Agent (Local Mode)")
    print("Type 'exit' to quit.\n")

    user_id = input("Enter your phone or user ID: ").strip()
    user_name = input("Enter your name: ").strip()

    #Try to load previous session
    previous = load_session(user_id)
    if previous:
        print(f"\n✅ Resuming previous session for {user_name} ({user_id})")
        return previous

    # Create new session
    state = SessionState(
        user={
            "id": user_id,
            "channel": "telegram",
            "name": user_name,
            "msisdn": user_id,
            "vip": False,
        },
        message={"text": "", "text_clean": None},
        nlu={},
        dialog=[],
        context={
            "locale": "en",
            "handoff": False,
            "last_intent": None,
        },
        # business={"customer_id": None, "balance": None, "plan": None, "ticket_id": None},
        # effects={"crm": None, "ticket": None, "notify": None},
        meta={
            "started_at": datetime.datetime.now().isoformat(),
            "logs": [],
            "errors": [],
        },
    )

    print(f"\n✅ Session started for {user_name} ({user_id})")
    print("--------------------------------------------------")
    return state



async def chat_loop():
    """Interactive chat loop for local testing."""
    state = await start_session()

    while True:
        user_input = input("🧑 You: ").strip()
        if user_input.lower() in ["exit", "quit"]:
            print("👋 Exiting chat. Session saved.")
            save_session(state)
            break

        # Update message
        state.message["text"] = user_input

        # Process message through LangGraph
        final_state = await main_graph(state)
        # Display bot reply
        if isinstance(final_state.dialog, list) and final_state.dialog:
            bot_reply = final_state.dialog[-1]["text"]
        else:
            bot_reply = "No response generated."

        print(f"🤖 Bot: {bot_reply}\n")

        # Save session to MySQL
        save_session(final_state)
        state = final_state


if __name__ == "__main__":
    try:
        asyncio.run(chat_loop())
    except KeyboardInterrupt:
        print("\n👋 Chat terminated by user.")
    except Exception as e:
        print(f"[Main] ❌ Unexpected error: {e}")

