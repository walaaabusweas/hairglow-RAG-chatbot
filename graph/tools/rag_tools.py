import os
import json
import asyncio
from dotenv import load_dotenv

from graph.state_schema import SessionState
from langchain_community.vectorstores import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

async def rag_node(user_question: str, state: SessionState) -> str:
    try:
        # 1️⃣ تحميل البيانات من ملف JSON
        with open("HairGlow_data.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        documents = []

        # 2️⃣ المنتجات
        for product in data["product_list"]:
            text = f"""
            Product Name: {product['product_name']}
            Category: {product['category']}
            Price: {product['price']}
            Size: {product['size']}
            Description: {product['description']}
            """
            documents.append(Document(page_content=text, metadata={"category": product["category"], "type": "product", "location": "all"}))

        # 3️⃣ معلومات الشركة والتوصيل
        company_info = data["company_info"]
        delivery_info = company_info["delivery"]

        company_text = f"""
        Company: {company_info['name']}
        Description: {company_info['description']}
        Payment Methods: {", ".join(company_info['payment_methods'])}
        Email: {company_info['contact_email']}
        Phone: {company_info['contact_phone']}
        """
        documents.append(Document(page_content=company_text, metadata={"category": "company_info", "type": "company", "location": "all"}))

        for city, info in delivery_info.items():
            delivery_text = f"Delivery in {city}: price is {info['price']} EGP, delivery time takes {info['time']}"
            documents.append(Document(
                page_content=delivery_text,
                metadata={"category": "delivery_info", "type": "delivery", "location": city}
            ))

        # 4️⃣ تقسيم النصوص
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200)
        splitted_docs = text_splitter.split_documents(documents)

        # 5️⃣ إنشاء الـ Vectorstore
        embeddings = OpenAIEmbeddings(model="text-embedding-ada-002")
        vectorstore = Chroma.from_documents(splitted_docs, embeddings)

        llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0)

        # 6️⃣ البحث المستقر (تحديد الـ Filter يدوياً وبدون SelfQueryRetriever)
        city_name = state.delivery.get("city_name") if hasattr(state, "delivery") else None

        # لو كانت النية هي التوصيل وتم تحديد المدينة في الـ State، نفلتر بـ location صراحة
        if city_name:
            # استرجاع مستندات المدينة المحددة + مستندات عامة
            retrieved_docs = vectorstore.similarity_search(
                query=user_question,
                k=3,
                filter={"location": city_name}
            )
            # لو لم يجد نتائج بالفلتر، نقوم بالبحث العام كـ Fallback
            if not retrieved_docs:
                retrieved_docs = vectorstore.similarity_search(query=user_question, k=3)
        else:
            retrieved_docs = vectorstore.similarity_search(query=user_question, k=3)

        context = "\n\n".join([doc.page_content for doc in retrieved_docs]) if retrieved_docs else "No specific context found."

        # 7️⃣ إعداد الـ Prompt
        template = f"""
        You are a friendly and cheerful assistant specialized in HairGlow products. You have the following context details:
        
        {context}

        ⚡ General Instructions:
        - If the user asks a general question about a hair problem, only mention the product name (only one product).
        - If the user asks specifically about price or size, provide these details.
        - Answer in a friendly, concise, and easy-to-understand manner with emojis.
        - If the user asks about delivery time, answer using the exact delivery time details from the provided context.
        - If the user asks about price, always answer ONLY in EGP currency (Egyptian Pounds) 💰.
        - If the user asks about delivery (without specifying a city), reply:  
          "We provide delivery to all cities in Egypt. Please share your city so I can give you exact cost and time 🚚"

        User question: {user_question}
        """

        prompt = PromptTemplate(
            input_variables=["context", "user_question"],
            template=template
        )

        response = await llm.ainvoke(prompt.format(user_question=user_question, context=context))
        final_answer = response.content if hasattr(response, "content") else str(response)

    except Exception as e:
        print(f"[RAG Error]: {e}")
        final_answer = f"An internal error occurred: {str(e)}"

    return final_answer