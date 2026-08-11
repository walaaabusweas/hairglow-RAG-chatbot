# ------------------------------------------------------------------
# 3. Node جديدة للرد على استعلام حالة الطلب (check_order_status)
# ------------------------------------------------------------------

import uuid
from datetime import datetime
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from graph.state_schema import SessionState
import re
async def check_order_status_node(state: SessionState) -> SessionState:
    """
    Node to check order status, supporting explicit Order IDs from user text.
    """
    user_text = state.message.get("text", "")
    
    # 1. استخراج الـ Order ID إن وُجد في جملة المستخدم (مثال: #8d852129 أو 8d852129)
    requested_id_match = re.search(r"#?([a-f0-9]{8})", user_text.lower())
    requested_id = requested_id_match.group(1) if requested_id_match else None

    last_order = getattr(state, "last_order", {}) or {}
    last_order_id = last_order.get("order_id")

    # 2. تحديد الطلب المستهدف (الطلب المكتوب في الجملة OR آخر طلب بالـ State)
    if requested_id and requested_id == last_order_id:
        target_order = last_order
    elif requested_id:
        # هنا يمكنك قراءة الطلب من ملف الطلبات أو قاعدة البيانات عبر رقم الـ ID
        # للتبسيط إذا لم يكن هو الطلب الأخير:
        target_order = {"order_id": requested_id, "order_status": "Confirmed"}
    else:
        target_order = last_order

    order_id = target_order.get("order_id")
    
    if order_id:
        item_obj = target_order.get("item", {})
        p_name = (item_obj.get("name") if isinstance(item_obj, dict) else None) or "your product"
        loc = target_order.get("delivery_location") or "your registered delivery address"

        response = (
            f"Yes, your order (**#{order_id}**) for **{p_name}** "
            f"has been confirmed! ✅ It is currently being prepared for delivery to **{loc}** 🚚."
        )
    else:
        response = "You don't have any active confirmed orders at the moment. Would you like to place a new order? 😊"

    state.dialog.append({"role": "assistant", "text": response})
    return state