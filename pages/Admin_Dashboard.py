# pages/Admin_Dashboard.py
"""
An Admin Dashboard to view and analyze user feedback from the RAG system.
This page is only accessible to users with the 'admin' role.
"""
import streamlit as st
import pandas as pd
import os

# --- Page Configuration ---
st.set_page_config(
    page_title="Admin Dashboard",
    page_icon="📊",
    layout="wide"
)

# --- Security Check ---
# Ensure the user is logged in and has the 'admin' role.
if 'user' not in st.session_state or st.session_state.user is None:
    st.warning("Please log in to access the dashboard.")
    st.stop() # Stop script execution if not logged in

if 'admin' not in st.session_state.user['roles']:
    st.error("⛔ You do not have permission to view this page.")
    st.stop() # Stop script execution if user is not an admin

# --- Data Loading ---
LOG_FILE = "feedback_log.csv"

@st.cache_data
def load_feedback_data():
    """Loads the feedback log into a pandas DataFrame."""
    if os.path.exists(LOG_FILE):
        return pd.read_csv(LOG_FILE)
    return pd.DataFrame() # Return empty DataFrame if file doesn't exist

# --- Main Dashboard UI ---
st.title("📊 RAG System Admin Dashboard")
st.markdown("Monitor system performance and analyze user feedback to identify areas for improvement.")

df = load_feedback_data()

if df.empty:
    st.info("The feedback log is currently empty. No data to display.")
else:
    # --- Key Performance Indicators (KPIs) ---
    st.header("📈 Performance Metrics")
    
    total_feedback = len(df)
    positive_ratings = len(df[df['rating'] == 'positive'])
    negative_ratings = len(df[df['rating'] == 'negative'])
    satisfaction_score = (positive_ratings / total_feedback) * 100 if total_feedback > 0 else 0

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Feedback Entries", f"{total_feedback}")
    col2.metric("👍 Positive Ratings", f"{positive_ratings}")
    col3.metric("👎 Negative Ratings", f"{negative_ratings}")
    
    st.progress(int(satisfaction_score) / 100)
    st.write(f"**Overall Satisfaction Score:** {satisfaction_score:.2f}%")
    
    st.divider()

    # --- Analysis of Negative Feedback ---
    st.header("🔍 Analyze Negative Feedback")
    
    negative_df = df[df['rating'] == 'negative'].copy()
    
    if negative_df.empty:
        st.success("✅ No negative feedback recorded yet. Great job!")
    else:
        st.warning(f"Found {len(negative_df)} interactions with negative feedback. Review these to improve the system.")
        
        # Displaying the negative feedback for detailed review
        for index, row in negative_df.iterrows():
            with st.expander(f"**Question:** {row['question']}"):
                st.markdown(f"**Answer Given:**")
                st.info(row['answer'])
                if pd.notna(row.get('text_feedback')) and str(row.get('text_feedback', '')).strip():
                    st.markdown(f"**User Feedback:**")
                    st.warning(row['text_feedback'])
                st.markdown(f"**Retrieved Sources:**")
                st.text(row['sources'])
                st.markdown(f"**Timestamp:** `{row['timestamp']}`")
    
    st.divider()

    # --- Text Feedback Analysis ---
    if 'text_feedback' in df.columns:
        st.header("💬 Text Feedback Analysis")
        text_feedback_df = df[df['text_feedback'].notna() & (df['text_feedback'] != '')].copy()
        
        if not text_feedback_df.empty:
            st.write(f"Found {len(text_feedback_df)} entries with detailed text feedback.")
            
            # Show text feedback by rating
            for rating_type in ['positive', 'negative']:
                rating_feedback = text_feedback_df[text_feedback_df['rating'] == rating_type]
                if not rating_feedback.empty:
                    st.subheader(f"{'👍' if rating_type == 'positive' else '👎'} {rating_type.capitalize()} Feedback")
                    for idx, row in rating_feedback.iterrows():
                        st.text_area(
                            f"Q: {row['question'][:50]}...",
                            value=row['text_feedback'],
                            height=80,
                            disabled=True,
                            key=f"feedback_{idx}"
                        )
        else:
            st.info("No text feedback provided yet.")
    
    st.divider()
    
    # --- Full Feedback Log ---
    with st.expander("Show Full Feedback Log"):
        st.dataframe(df, use_container_width=True)
