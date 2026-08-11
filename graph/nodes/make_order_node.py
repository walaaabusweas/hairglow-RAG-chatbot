import uuid
from datetime import datetime
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from graph.state_schema import SessionState
from graph.tools.rag_tools import rag_node
from graph.tools.save_order import save_order_to_file
from graph.tools.invoice_tools import print_invoice_tool


async def make_order_node(state: SessionState) -> SessionState:
    """
    Node to create a new order and manage order lifecycle.
    """
    try:
        user_message = state.message.get("text", "")

        # إذا كان هناك طلب أكد سابقاً ولم يقدم المستخدم منتجاً جديداً صريحاً
        if state.order_info.get("order_status") == "completed" and not state.order_info["item"].get("name"):
            last_order_id = getattr(state, "last_order", {}).get("order_id", "Previous Order")
            state.dialog.append({
                "role": "assistant", 
                "text": f"Your order (#{last_order_id}) has already been confirmed! ✅ Would you like to place a new order for another product?"
            })
            return state

        product_name = state.order_info["item"].get("name")
        product_quantity = state.order_info["item"].get("quantity")
        delivery_location = state.order_info.get("delivery_location")
        phone = state.order_info.get("phone")

        final_response = ""

        # ------------------------------------------------------------------
        # 1. Slot-Filling Checks (التأكد من البيانات المطلوب إكمالها)
        # ------------------------------------------------------------------
        if not product_name:
            final_response = "What is the name of the product you would like to order?"

        elif not product_quantity:
            final_response = "Please specify the quantity you want for your order."

        elif not delivery_location:
            final_response = "What is the delivery address?"

        elif not phone:
            final_response = "What is the phone number?"

        # ------------------------------------------------------------------
        # 2. إكمال الطلب وحساب الفاتورة
        # ------------------------------------------------------------------
        else:
            order_id = str(uuid.uuid4())[:8]
            price = await rag_node(f"extract whats price for {product_name}", state=state)
            cost_delivery = "100"

            order = {
                "order_id": order_id,
                "order_status": "Confirmed",
                "delivery_location": delivery_location,
                "item": {
                    "name": product_name,
                    "size": None,
                    "quantity": product_quantity,
                },
                "phone": phone,
                "cost_delivery": cost_delivery,
                "order_price": price,
            }

            print(f"[DEBUG] Extracted product price: {price}")
            
            save_order_to_file(order_data=order)
            state.order_info.update(order)
            
            final_response = await print_invoice_tool(state=state)

            # 🚨 ترحيل الطلب وتغيير الحالة لـ completed لمنع تكرار الفواتير
            state.last_order = order.copy()
            state.order_info = {
                "order_id": order_id,
                "order_status": "completed",
                "delivery_location": None,
                "phone": None,
                "item": {"name": None, "quantity": 1, "size": None},
                "cost_delivery": None,
                "order_price": None,
            }

        state.dialog.append({"role": "assistant", "text": final_response})

    except Exception as e:
        state.dialog.append({
            "role": "assistant",
            "text": f"An internal error occurred: {str(e)}"
        })

    return state


