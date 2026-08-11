from langgraph.graph import StateGraph, END
from graph.state_schema import SessionState
from graph.session_manager import _dict_to_state

# Import workflow nodes
from graph.nodes.nlu_node import nlu_process as nlu_process
from graph.nodes.product_details_node import product_details_node as product_details_node
from graph.nodes.recommend_node import recommend_product_node as  recommend_product_node
from graph.nodes.delivery_node import delivery_node as delivery_node
from graph.nodes.make_order_node import make_order_node as make_order_node
from graph.nodes.normalize_node import normalize_text_node as normalize_text_node
from graph.nodes.unknown_node import unknown_node as unknown_node
from graph.nodes.check_order_status_node import check_order_status_node as check_order_status_node
import json

def nlu_to_next_node(state):
    """
  The following nodes are determined based on the intent in state.nlu.   
 """
    intent = state.nlu.get("intent", "")
    
    if intent == "recommend_product":
        return "recommend_product_node"
    elif intent == "ask_product_details":
        return "product_details_node"
    elif intent == "ask_delivery":
        return "delivery_node"
    elif intent == "make_order":
        return "make_order_node"
    elif intent == "check_order_status":
        return "check_order_status_node"
    elif intent == "unknown":
         return "unknown"
    else:
        # fallback لأي intent غير معروف
        return None

# ------------------------------------------------------
# Build the LangGraph
# ------------------------------------------------------
def build_graph() -> StateGraph:
    """Construct and link all workflow nodes for the  AI Agent."""
    graph = StateGraph(SessionState)

    # Register nodes
    graph.add_node("nlu_node", nlu_process)
    graph.add_node("recommend_product_node", recommend_product_node)
    graph.add_node("product_details_node", product_details_node)
    graph.add_node("delivery_node", delivery_node)
    graph.add_node("make_order_node", make_order_node)
    graph.add_node("nlu_to_next_node", nlu_to_next_node)
    graph.add_node("normalize_text_node",normalize_text_node)
    graph.add_node("unknown_node",unknown_node)
    graph.add_node("check_order_status_node",check_order_status_node)
    # graph.add_node("response", reply)
    # graph.add_node("logging", record_interaction)
    # Define graph flow
    graph.add_edge("normalize_text_node","nlu_node")
    graph.add_conditional_edges(
        "nlu_node",
        lambda state: state.nlu.get("intent"),  # تفحص النية المستخرجة
        {
            "recommend_product": "recommend_product_node",
            "ask_product_details": "product_details_node",
            "ask_delivery":"delivery_node",
            "make_order":"make_order_node",
            "check_order_status":"check_order_status_node",
            "unknown":"unknown_node",
            None: "unknown_node"  # أي intent غير معروف أو فارغ
        }
    )

    # Edges from nodes لنهاية المحادثة
    graph.add_edge("recommend_product_node", END)
    graph.add_edge("product_details_node", END)
    graph.add_edge("delivery_node", END)
    graph.add_edge("make_order_node", END)
    graph.add_edge("unknown_node", END)
    graph.add_edge("check_order_status_node", END)

    # Set entry point
    graph.set_entry_point("normalize_text_node")
    return graph


# ------------------------------------------------------
# Main Graph Execution Function
# ------------------------------------------------------


    
async def main_graph(state: SessionState) -> SessionState:
    """
    Executes the compiled LangGraph pipeline for the AI agent.
    Ensures the state is preserved and all dialogs are stored.
    """
    try:
        user_id = state.user.get("id")
        user_text = state.message.get("text", "")

        # Build & compile graph
        graph = build_graph()
        compiled = graph.compile()

        # Run graph
        final_state = await compiled.ainvoke(state)
        print(f"mdfmofofddf{type(final_state)}")
         # تأكد أن final_state من نوع SessionState
        if not isinstance(final_state, SessionState):
            # print("[Graph] ❌ final_state is not SessionState, converting...")
            if isinstance(final_state, dict):
                # final_state = SessionState(**final_state)
                final_state = _dict_to_state(final_state)
            else:
                # fallback آمن
                final_state = SessionState(
                    user={"id": None, "name": None},
                    message={"text": ""},
                    dialog=[]
                )

        # تأكد أن dialog موجود
        if not hasattr(final_state, "dialog") or not isinstance(final_state.dialog, list):
            final_state.dialog = []

        print(f"[Graph] ✅ Completed conversation pipeline for user {state.user.get('id')}")
        print(f"the problem is here{state.nlu.get('intent')}")
        

        return final_state

    except Exception as e:
        # سجل الخطأ في state
        if hasattr(state, "meta") and isinstance(state.meta, dict):
            state.meta.setdefault("errors", []).append({"node": "graph", "error": str(e)})

        print(f"[Graph] ❌ Execution error: {e}")

        # fallback آمن للـ dialog
        if not hasattr(state, "dialog") or not isinstance(state.dialog, list):
            state.dialog = []
        state.dialog.append({"role": "assistant", "text": "An internal error occurred. Please try again."})
        return state
