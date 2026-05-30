import streamlit as st
import os
from agent import app  # Imports your compiled LangGraph state machine

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Agentic BI Assistant", page_icon="📊")
st.title("Agentic BI Assistant 🤖📊")
st.markdown("Ask me anything about our digital media store's data (Customers, Invoices, Employees, Tracks).")

# Load the schema to pass into the state
with open("database_schema.txt", "r") as f:
    SCHEMA_TEXT = f.read()

# --- SESSION STATE (Chat History) ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous chat messages on app rerun
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- CHAT INPUT & EXECUTION ---
if prompt := st.chat_input("E.g., Which sales rep has the most customers?"):
    
    # 1. Display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Display assistant response
    with st.chat_message("assistant"):
        # We use a status expander so the user can see the "brain" working
        with st.status("Agent routing workflow...", expanded=True) as status:
            
            initial_state = {
                "user_question": prompt,
                "database_schema": SCHEMA_TEXT,
                "generated_sql": None,
                "execution_result": None,
                "error_occurred": False,
                "retry_count": 0,
                "final_narrative": None
            }
            
            final_state = None
            
            # Use .stream() to watch the LangGraph nodes execute in real-time
            for output in app.stream(initial_state):
                for node_name, state_update in output.items():
                    st.write(f"🔄 **Executing Node:** `{node_name}`")
                    
                    # If the node generated SQL, show it
                    if node_name == "generate_sql":
                        st.code(state_update.get("generated_sql", ""), language="sql")
                        
                    # If the node executed SQL, report success or failure
                    elif node_name == "execute_sql":
                        if state_update.get("error_occurred"):
                            # This will now print the EXACT Python or Postgres error to your screen
                            st.error(f"Error Caught: {state_update.get('execution_result')}")
                        else:
                            st.success("SQL Executed Successfully!")
                            
                final_state = state_update # Keep track of the final state
                
            status.update(label="Workflow Complete!", state="complete", expanded=False)

        # 3. Output the final synthesized business narrative
        final_answer = final_state.get("final_narrative", "Error generating response.")
        st.markdown(final_answer)
        st.session_state.messages.append({"role": "assistant", "content": final_answer})