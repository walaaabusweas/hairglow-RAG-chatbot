from datetime import datetime
from graph.state_schema import SessionState
import re
async def print_invoice_tool(state: SessionState) -> str:
    """
    Tool to print an invoice for the confirmed order.
    It generates a formatted text invoice based on the order details.
    """
    try:
        order = state.order_info
        print(f"orkkrkrkrkrder{order}")
        # Ensure order is confirmed
        if order.get("order_status", "").lower() != "confirmed":
            return "The order has not been confirmed yet. Please confirm the order before printing the invoice."

        # Extract order details
        order_id = order.get("order_id", "N/A")
        product_name = order["item"].get("name", "N/A")
        quantity = int(order["item"].get("quantity", 0))
        delivery_location = order.get("delivery_location", "N/A")
        phone = order.get("phone", "N/A")
        order_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        order_price_text = str(order.get("order_price", "0"))
        cost_delivery_text = str(order.get("cost_delivery", "0"))

        order_price_match = re.search(r"\d+", order_price_text)
        cost_delivery_match = re.search(r"\d+", cost_delivery_text)

        order_price = int(order_price_match.group()) if order_price_match else 0
        cost_delivery = int(cost_delivery_match.group()) if cost_delivery_match else 0
        
        total_price = (quantity * order_price) + cost_delivery

        # Build invoice text
        invoice_text = (
            f"🧾 **HairGlow Order Invoice** 🧾\n\n"
            f"Order ID: {order_id}\n"
            f"Date: {order_date}\n"
            f"Status: Confirmed ✅\n\n"
            f"Product: {product_name}\n"
            f"Quantity: {quantity}\n"
            f"Order Price: {order_price}\n"
            f"Delivery Cost: {cost_delivery}\n\n"
            f"Delivery Location: {delivery_location}\n"
            f"Payment Method: Cash on delivery \n"
            f"Phone: {phone}\n\n"
            f"The TOTAL PRICE is {total_price}\n\n"
            f"You will be contacted soon to deliver your order..Thank you for shopping with HairGlow! 💖"
        )

        return invoice_text

    except Exception as e:
        return f"An error occurred while generating the invoice: {str(e)}"
