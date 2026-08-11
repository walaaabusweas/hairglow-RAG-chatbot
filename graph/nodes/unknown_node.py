from graph.state_schema import SessionState
from graph.tools.rag_tools import rag_node 


async def unknown_node(state: SessionState) -> SessionState:
 user_message = state.message.get("text", "")
 final_response =  await rag_node(user_message,state)
 state.dialog.append({"role": "assistant", "text": final_response})

 return state