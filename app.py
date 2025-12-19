
import streamlit as st
import os
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage

import config
from auth import check_login
from rag_pipeline import RAGPipeline, get_vector_store
from feedback_logger import initialize_log_file, log_feedback


st.set_page_config(
    page_title="MNIT AI Assistant",
    page_icon="🎓",
    layout="wide"
)

load_dotenv()
initialize_log_file()

@st.cache_resource
def load_rag_pipeline():
    """Loads the RAG pipeline."""
    if not os.path.exists(config.PERSIST_DIRECTORY):
        st.error(f"Vector store not found at {config.PERSIST_DIRECTORY}. Please run build_vector_store.py first.")
        return None
    try:
        vector_store = get_vector_store(config.PERSIST_DIRECTORY, config.EMBEDDING_MODEL_NAME)
        return RAGPipeline(
            vector_store=vector_store,
            llm_model_name=config.LLM_MODEL_NAME,
            llm_temperature=config.LLM_TEMPERATURE,
            retriever_k=config.RETRIEVER_K
        )
    except Exception as e:
        error_msg = str(e)
        if "no such column" in error_msg.lower() or "sqlite3.OperationalError" in error_msg:
            st.error(
                f"⚠️ ChromaDB schema error detected. The vector store database is outdated.\n\n"
                f"**To fix this, please run:**\n"
                f"```bash\n"
                f"python build_vector_store.py\n"
                f"```\n\n"
                f"This will rebuild the vector store with the correct schema."
            )
        else:
            st.error(f"Error loading RAG pipeline: {error_msg}")
        return None

rag_pipeline = load_rag_pipeline()


if 'user' not in st.session_state:
    st.session_state.user = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "last_response" not in st.session_state:
    st.session_state.last_response = {}
if "last_question" not in st.session_state:
    st.session_state.last_question = ""


if st.session_state.user is None:
    st.title("🔐 Login to MNIT AI Assistant")
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        
        if submitted:
            user_data = check_login(username, password)
            if user_data:
                st.session_state.user = user_data
                st.rerun() 
            else:
                st.error("Invalid username or password")


else:
    with st.sidebar:
        st.write(f"Welcome, **{st.session_state.user['username']}**!")
        st.write(f"Roles: `{', '.join(st.session_state.user['roles'])}`")
        if st.button("Logout"):
            st.session_state.user = None
            st.session_state.chat_history = [] 
            st.rerun()

    st.title("🎓 MNIT AI Assistant (Secure)")

    
    for message in st.session_state.chat_history:
        if isinstance(message, AIMessage):
            with st.chat_message("assistant"):
                st.markdown(message.content)
        elif isinstance(message, HumanMessage):
            with st.chat_message("user"):
                st.markdown(message.content)

    
    if prompt := st.chat_input("Ask a question based on your access level..."):
        if rag_pipeline is None:
            st.error("RAG pipeline not loaded. Please check logs.")
            st.stop()
        
        st.session_state.last_question = prompt
        st.session_state.chat_history.append(HumanMessage(content=prompt))
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Searching secure documents..."):
                user_roles = st.session_state.user.get("roles", ["public"])
                response = rag_pipeline.invoke(prompt, st.session_state.chat_history, user_roles=user_roles)
                
                st.session_state.last_response = response
                answer = response.get("answer", "No answer found.")
                sources = response.get("sources", [])
            
            st.markdown(answer)
            if sources:
                with st.expander("Show Sources"):
                    for source in sources:
                        st.info(f"Source: {source.metadata.get('source', 'N/A')}, Page: {source.metadata.get('page')}, Role: {source.metadata.get('access_role')}")
                        st.text(f"Content: {source.page_content[:250]}...")
        
        st.session_state.chat_history.append(AIMessage(content=answer, additional_kwargs={"sources": sources}))
        st.rerun()

    
    if st.session_state.last_response:
        st.write("---")
        st.subheader("💬 Provide Feedback")
        st.markdown("Your feedback helps improve future responses!")
        
        feedback_cols = st.columns([1, 1, 1])
        with feedback_cols[0]:
            positive_clicked = st.button("👍 Good Answer", use_container_width=True)
        with feedback_cols[1]:
            negative_clicked = st.button("👎 Bad Answer", use_container_width=True)
        with feedback_cols[2]:
            skip_clicked = st.button("⏭️ Skip", use_container_width=True)
        
        
        text_feedback = st.text_area(
            "Optional: Tell us more about your feedback (what was helpful, what could be improved, etc.)",
            height=100,
            placeholder="E.g., 'The answer was accurate but could be more concise' or 'Great explanation, very helpful!'",
            key="feedback_text"
        )
        
        if positive_clicked:
            log_feedback(st.session_state.last_question, st.session_state.last_response, "positive", text_feedback)
            st.success("✅ Thank you for your positive feedback! This helps us improve.")
            st.session_state.last_response = None  
            st.session_state.last_question = ""
            st.rerun()
        elif negative_clicked:
            log_feedback(st.session_state.last_question, st.session_state.last_response, "negative", text_feedback)
            st.warning("⚠️ Thank you for your feedback. We'll use this to improve future responses.")
            st.session_state.last_response = None  
            st.session_state.last_question = ""
            st.rerun()
        elif skip_clicked:
            st.session_state.last_response = None 
            st.session_state.last_question = ""
            st.rerun()

