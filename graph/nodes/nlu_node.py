import os
import re
from typing import Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from graph.state_schema import SessionState
from helper.match_intent import matcher

class ExtractedEntities(BaseModel):
    product_name: Optional[str] = Field(default=None, description="General product name for details/recommendation")
    order_product_name: Optional[str] = Field(default=None, description="Product name specifically requested for order")
    quantity: Optional[int] = Field(default=None, description="Order quantity")
    location: Optional[str] = Field(default=None, description="City or delivery address")
    phone: Optional[str] = Field(default=None, description="Customer phone number")

class NLUResponse(BaseModel):
    intent: str = Field(description="Detected intent: recommend_product, ask_product_details, ask_delivery, make_order, check_order_status, or unknown")
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    entities: ExtractedEntities = Field(default_factory=ExtractedEntities)
    summary: str = Field(description="Brief summary of user intent")

llm = ChatOpenAI(model_name="gpt-4o-mini", temperature=0, api_key=os.getenv("OPENAI_API_KEY"))
structured_entity_chain = llm.with_structured_output(ExtractedEntities)
structured_nlu_chain = llm.with_structured_output(NLUResponse)


def _clean_product_name(raw_name: Optional[str]) -> Optional[str]:
    if not raw_name:
        return None
    generic_terms = {
        "shampoo", "hair shampoo", "oil", "serum", "this", 
        "product", "this shampoo", "it", "item", "another thing", "something",
        "i want to make another order", "make another order", "another order"
    }
    if raw_name.strip().lower() in generic_terms:
        return None
    return raw_name.strip()


async def nlu_process(state: SessionState) -> SessionState:
    user_text = state.message.get("text", "").strip()
    print(f"user_text: {user_text}")
    if not user_text:
        state.nlu = {"intent": "empty", "confidence": 0.0, "entities": {}, "summary": ""}
        return state

    fast_intent, score = matcher.predict_intent(user_text)
    print(f"Fast intent: {fast_intent}, Score: {score}")

    is_ordering_context = (state.nlu.get("intent") == "make_order")
    active_order = state.order_info.get("item", {})

    waiting_for_product = is_ordering_context and not active_order.get("name")
    waiting_for_quantity = is_ordering_context and not active_order.get("quantity")
    waiting_for_location = is_ordering_context and not state.order_info.get("delivery_location")
    waiting_for_phone = is_ordering_context and not state.order_info.get("phone")

    # 🔢 1. حالة انتظار الكمية
    if waiting_for_quantity and not waiting_for_product:
        qty_match = re.search(r"\b(\d+|one|two|three|four|five)\b", user_text.lower())
        if qty_match:
            val = qty_match.group(1)
            num_map = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
            quantity_val = num_map.get(val, int(val) if val.isdigit() else 1)

            print(f"🔢 [Context Override] Captured Order Quantity: {quantity_val}")
            state.order_info["item"]["quantity"] = quantity_val
            state.nlu.update({
                "intent": "make_order",
                "confidence": 1.0,
                "entities": {"quantity": quantity_val},
                "summary": "Quantity captured for active order"
            })
            _update_state_from_nlu(state, "make_order", {"quantity": quantity_val})
            return state

    # 📞 2. حالة انتظار رقم الهاتف (مرونة أكبر مع الأرقام المدخلة)
    if waiting_for_phone and not waiting_for_product:
        # التقاط أي تسلسل أرقام يتجاوز 6 أرقام حتى لو احتوى على رموز أو بادئات
        phone_match = re.search(r"(\+?\d[\d\s\-]{5,15}\d)", user_text)
        if phone_match or any(char.isdigit() for char in user_text):
            phone_num = phone_match.group(1).replace(" ", "") if phone_match else re.sub(r"[^\d+]", "", user_text)
            print(f"📞 [Context Override] Captured Phone Number: '{phone_num}'")
            state.order_info["phone"] = phone_num
            state.nlu.update({
                "intent": "make_order",
                "confidence": 1.0,
                "entities": {"phone": phone_num},
                "summary": "Phone number captured for active order"
            })
            _update_state_from_nlu(state, "make_order", {"phone": phone_num})
            return state

    # 📍 3. حالة انتظار العنوان
    if waiting_for_location and not waiting_for_product:
        if not fast_intent or fast_intent in ["make_order", "ask_delivery"]:
            extracted = await structured_entity_chain.ainvoke([
                SystemMessage(content="Extract location, phone, or quantity if present in the text."),
                HumanMessage(content=user_text)
            ])
            
            loc = extracted.location or user_text
            if loc:
                state.order_info["delivery_location"] = loc
                print(f"📍 [Context Override] Captured & Saved delivery location: '{loc}'")

                state.nlu.update({
                    "intent": "make_order",
                    "confidence": 1.0,
                    "entities": {"location": loc},
                    "summary": "Location captured during active order context"
                })
                _update_state_from_nlu(state, "make_order", {"location": loc})
                return state

    # 🎯 4. حالة انتظار اسم المنتج
    if waiting_for_product:
        if not fast_intent or fast_intent == "make_order":
            print("🐢 [LLM Context Evaluator] Verifying if user provided a product name or asked for recommendation...")
            
            eval_prompt = (
                "You are an NLU analyzer for HairGlow store.\n"
                "The system is waiting for the user to provide a SPECIFIC product name to order.\n"
                "Analyze the user's input:\n"
                "- If the user provided an actual product name, set intent='make_order' and extract 'order_product_name'.\n"
                "- If the user just wants to start a new order without specifying a product yet, set intent='make_order' and leave 'order_product_name' NULL.\n"
                "- If the user is describing a hair problem or asking for advice, set intent='recommend_product'."
            )

            try:
                parsed_result: NLUResponse = await structured_nlu_chain.ainvoke([
                    SystemMessage(content=eval_prompt),
                    HumanMessage(content=f"User message: {user_text}")
                ])

                detected_intent = parsed_result.intent

                if detected_intent != "make_order":
                    print(f"🔄 [Context Switch via LLM] User requested '{detected_intent}' instead of providing product name.")
                    state.order_info["order_status"] = "none"
                    fast_intent = detected_intent
                else:
                    extracted_entities = parsed_result.entities.model_dump(exclude_none=True)
                    clean_name = _clean_product_name(extracted_entities.get("order_product_name"))
                    
                    if clean_name:
                        print(f"🎯 [Context Override via LLM] Captured product name '{clean_name}' for active order context.")
                        state.nlu.update({
                            "intent": "make_order",
                            "confidence": 1.0,
                            "entities": {"order_product_name": clean_name},
                            "summary": "Product name provided for active order continuation"
                        })
                        _update_state_from_nlu(state, "make_order", {"order_product_name": clean_name})
                        return state

            except Exception as e:
                print(f"[LLM Context Evaluator Error]: {e}")

    # 5. استكمال Fast Intent
    if fast_intent:
        print(f"⚡ [Fast NLU] Intent detected locally via Matcher: {fast_intent} (Score: {score})")
        entities_dict = {}
        if fast_intent in ["make_order", "ask_delivery", "ask_product_details"]:
            extracted = await structured_entity_chain.ainvoke([
                SystemMessage(content="Extract relevant entities (product_name, order_product_name, quantity, location, phone) from the text."),
                HumanMessage(content=user_text)
            ])
            entities_dict = extracted.model_dump(exclude_none=True)

        state.nlu.update({
            "intent": fast_intent,
            "confidence": score,
            "entities": entities_dict,
            "summary": "Fast matcher prediction"
        })

        _update_state_from_nlu(state, fast_intent, entities_dict)
        return state

    # 6. Fallback LLM
    print("🐢 [LLM Fallback] Intent unclear locally, asking LLM...")
    try:
        parsed_result: NLUResponse = await structured_nlu_chain.ainvoke([
            SystemMessage(content="You are an NLU parser for HairGlow store. Extract intent and entities."),
            HumanMessage(content=f"User message: {user_text}")
        ])

        intent_str = parsed_result.intent
        entities_dict = parsed_result.entities.model_dump(exclude_none=True)

        if intent_str == "make_order":
            clean_p = _clean_product_name(entities_dict.get("order_product_name") or entities_dict.get("product_name"))
            entities_dict["order_product_name"] = clean_p

        state.nlu.update({
            "intent": intent_str,
            "confidence": parsed_result.confidence,
            "entities": entities_dict,
            "summary": parsed_result.summary
        })

        _update_state_from_nlu(state, intent_str, entities_dict)

    except Exception as e:
        print(f"[LLM Fallback Error]: {e}")
        state.nlu.update({"intent": "unknown", "confidence": 0.0, "entities": {}, "summary": "Error"})

    return state


def _update_state_from_nlu(state: SessionState, intent: str, entities: dict):
    if intent == "ask_product_details":
        extracted_p = _clean_product_name(entities.get("product_name"))
        p_name = extracted_p or state.product.get("product_name")
        if p_name:
            state.product["product_name"] = p_name

    elif intent == "ask_delivery":
        city = entities.get("location") or state.delivery.get("city_name")
        if city:
            state.delivery["city_name"] = city

    elif intent == "make_order":
        if state.order_info.get("order_status") == "completed":
            state.product["product_name"] = None
            state.order_info["item"]["name"] = None
            state.order_info["order_status"] = "in_progress"

        extracted_item = _clean_product_name(
            entities.get("order_product_name") or entities.get("product_name")
        )

        # 🎯 النقطة الجوهرية: نحدث الاسم فقط إذا وُجد اسم جديد، وإذا لم يوجد نحتفظ بالاسم القديم ولا نمسحه!
        if extracted_item:
            state.order_info["item"]["name"] = extracted_item
            state.product["product_name"] = extracted_item
        elif not state.order_info["item"].get("name"):
            # نأخذ الاسم من state.product إذا كان موجوداً ولم يُسجل في order_info بعد
            state.order_info["item"]["name"] = state.product.get("product_name")

        if entities.get("location"):
            state.order_info["delivery_location"] = entities["location"]
        if entities.get("quantity"):
            state.order_info["item"]["quantity"] = entities["quantity"]
        if entities.get("phone"):
            state.order_info["phone"] = entities["phone"]