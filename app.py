import streamlit as st
from langchain_core.messages import HumanMessage
from agent import app, guardrail  # Import the compiled graph and shield

st.set_page_config(page_title="Secure Agentic BI Assistant", page_icon="🤖", layout="wide")

st.title("🤖 Secure Agentic BI Assistant")
st.caption("Powered by LangGraph, OpenAI gpt-4o, and Supabase Postgres")

# Initialize session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if user_query := st.chat_input("Ask your database a business question..."):
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_query)
    st.session_state.messages.append({"role": "user", "content": user_query})

    # 1. Run Inbound Security Guardrail Check
    is_safe, safe_message = guardrail.validate_user_input(user_query)
    
    with st.chat_message("assistant"):
        if not is_safe:
            error_msg = f"🚨 **BLOCKED BY GUARDRAIL:** {safe_message}"
            st.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})
        else:
            # Create a status container to show live tool usage
            with st.status("🔄 Agent is investigating database...", expanded=True) as status:
                inputs = {"messages": [HumanMessage(content=safe_message)]}
                final_response = ""
                
                # Stream the graph execution
                for chunk in app.stream(inputs, stream_mode="values"):
                    last_msg = chunk["messages"][-1]
                    
                    # If the AI decides to call a tool
                    if last_msg.type == "ai" and last_msg.tool_calls:
                        for tool_call in last_msg.tool_calls:
                            st.write(f"🛠️ **Calling Tool:** `{tool_call['name']}`")
                            if tool_call['args']:
                                st.caption(f"Arguments: {tool_call['args']}")
                    
                    # If a tool returns data back to the AI
                    elif last_msg.type == "tool":
                        st.write(f"📥 **Tool Output Received** (Length: {len(last_msg.content)} chars)")
                
                # Extract the final answer text
                final_response = chunk["messages"][-1].content
                status.update(label="✅ Analysis Complete!", state="complete", expanded=False)
            
            # Display the final executive summary response
            st.markdown(final_response)
            st.session_state.messages.append({"role": "assistant", "content": final_response})