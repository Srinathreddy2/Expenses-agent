import streamlit as st
import pandas as pd
import google.generativeai as genai
import os
from dotenv import load_dotenv
import plotly.express as px

# Load environment variables
load_dotenv()

# Configure page
st.set_page_config(
    page_title="Personal Expenses Agent",
    page_icon="💸",
    layout="wide"
)

# Custom styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Global Backgrounds */
    .stApp {
        background-color: #0d1117;
        color: #c9d1d9;
    }
    
    .stSidebar {
        background-color: #161b22;
        border-right: 1px solid #30363d;
    }

    /* Animations */
    @keyframes fadeIn {
        0% { opacity: 0; }
        100% { opacity: 1; }
    }
    @keyframes slideUp {
        0% { opacity: 0; transform: translateY(20px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    @keyframes slideRight {
        0% { opacity: 0; transform: translateX(-20px); }
        100% { opacity: 1; transform: translateX(0); }
    }
    @keyframes pulseGlow {
        0% { box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3); }
        50% { box-shadow: 0 8px 32px 0 rgba(88, 166, 255, 0.15); }
        100% { box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3); }
    }

    /* Titles and Headers */
    h1, h2, h3 {
        color: #58a6ff !important;
        font-weight: 700;
        animation: slideUp 0.6s ease-out forwards;
    }

    /* Metric Cards with Glassmorphism */
    .metric-card {
        background: rgba(33, 38, 45, 0.6);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(88, 166, 255, 0.2);
        border-radius: 16px;
        padding: 24px;
        text-align: center;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        animation: slideUp 0.6s ease-out forwards, pulseGlow 3s infinite alternate;
    }
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 40px 0 rgba(88, 166, 255, 0.3);
        border: 1px solid rgba(88, 166, 255, 0.6);
        animation-play-state: paused;
    }
    .metric-value {
        font-size: 32px;
        font-weight: 700;
        color: #58a6ff;
        margin-top: 8px;
    }
    .metric-label {
        font-size: 14px;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        font-weight: 600;
    }
    
    /* Buttons & Inputs */
    .stTextInput input, .stFileUploader > div > div {
        background-color: #0d1117;
        color: #c9d1d9;
        border: 1px solid #30363d;
        border-radius: 8px;
        transition: all 0.3s ease;
    }
    
    .stTextInput input:focus {
        border-color: #58a6ff;
        box-shadow: 0 0 0 1px #58a6ff;
    }

    /* Chat Elements */
    .stChatMessage {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 10px;
        animation: slideUp 0.4s ease-out forwards;
    }
    .stChatFloatingInputContainer {
        background-color: #0d1117;
        border-top: 1px solid #30363d;
        padding-bottom: 20px;
        padding-top: 20px;
    }

    /* Dataframes */
    [data-testid="stDataFrame"] {
        background-color: #161b22;
        border-radius: 8px;
        padding: 10px;
        animation: fadeIn 0.8s ease-out forwards;
    }
</style>
""", unsafe_allow_html=True)

# Application state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "df" not in st.session_state:
    st.session_state.df = None

# Sidebar
with st.sidebar:
    st.title("💸 Expenses Agent Settings")
    
    api_key = st.text_input("Google Gemini API Key", type="password", value=os.environ.get("GEMINI_API_KEY", ""))
    if api_key:
        genai.configure(api_key=api_key)
        st.success("API Key configured!")
    else:
        st.warning("Please enter your Gemini API key to use the chat agent.")
        st.markdown("[Get a Gemini API Key](https://aistudio.google.com/app/apikey)")

    st.markdown("---")
    
    st.header("Upload Expenses")
    uploaded_file = st.file_uploader("Upload CSV or Excel file", type=["csv", "xlsx", "xls"])
    
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.session_state.df = df
            st.success("File uploaded successfully!")
        except Exception as e:
            st.error(f"Error loading file: {e}")

# Main View
st.title("Monthly Expenses Analyzer 🤖")
st.markdown("Upload your expenses and ask the AI agent for a deep analysis.")

if st.session_state.df is not None:
    df = st.session_state.df
    
    # Simple Dashboard
    st.subheader("Data Overview")
    
    # Try to find common expense columns
    numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns
    
    # Find amount column
    amount_col = None
    for col in numeric_cols:
        if any(keyword in col.lower() for keyword in ['amount', 'cost', 'price', 'spend', 'total']):
            amount_col = col
            break
    if not amount_col and len(numeric_cols) > 0:
        amount_col = numeric_cols[0]

    # Try to find categorical columns (for charts)
    cat_cols = df.select_dtypes(include=['object', 'category']).columns
    category_col = None
    for col in cat_cols:
        if any(keyword in col.lower() for keyword in ['category', 'type', 'group', 'class']):
            category_col = col
            break
            
    # Try to find date columns
    date_col = None
    for col in df.columns:
        if any(keyword in col.lower() for keyword in ['date', 'time', 'day']):
            date_col = col
            break

    if amount_col:
        total_spend = df[amount_col].sum()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Total Spend</div><div class="metric-value">${total_spend:,.2f}</div></div>', unsafe_allow_html=True)
        with col2:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Total Transactions</div><div class="metric-value">{len(df)}</div></div>', unsafe_allow_html=True)
        with col3:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Avg Transaction</div><div class="metric-value">${df[amount_col].mean():,.2f}</div></div>', unsafe_allow_html=True)
            
        st.markdown("<br>", unsafe_allow_html=True)

        # Add Charts
        if category_col:
            st.subheader("Spending Analysis")
            chart_col1, chart_col2 = st.columns(2)
            
            with chart_col1:
                # Group by category
                cat_df = df.groupby(category_col)[amount_col].sum().reset_index()
                cat_df = cat_df.sort_values(by=amount_col, ascending=False)
                fig_pie = px.pie(cat_df, values=amount_col, names=category_col, hole=0.4, 
                                 title="Spend by Category", 
                                 color_discrete_sequence=px.colors.sequential.Blues_r)
                fig_pie.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', 
                                      font=dict(color='#c9d1d9'), showlegend=False)
                fig_pie.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig_pie, use_container_width=True)
                
            with chart_col2:
                # If date is available, plot over time, else just a bar chart of top expenses
                if date_col:
                    try:
                        # Make a copy to avoid SettingWithCopyWarning, sort by date
                        df_time = df.copy()
                        df_time[date_col] = pd.to_datetime(df_time[date_col])
                        date_df = df_time.groupby(date_col)[amount_col].sum().reset_index().sort_values(by=date_col)
                        fig_trend = px.line(date_df, x=date_col, y=amount_col, title="Spending Trend",
                                            markers=True, line_shape="spline")
                        fig_trend.update_traces(line_color='#58a6ff')
                    except:
                        fig_trend = px.bar(cat_df.head(10), x=category_col, y=amount_col, title="Top Categories",
                                           color=amount_col, color_continuous_scale=px.colors.sequential.Blues)
                else:
                    fig_trend = px.bar(cat_df.head(10), x=category_col, y=amount_col, title="Top Categories",
                                       color=amount_col, color_continuous_scale=px.colors.sequential.Blues)
                
                fig_trend.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                                        font=dict(color='#c9d1d9'))
                fig_trend.update_xaxes(showgrid=False, title="")
                fig_trend.update_yaxes(showgrid=True, gridcolor='#30363d', title="")
                st.plotly_chart(fig_trend, use_container_width=True)
            
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("View Raw Data"):
        st.dataframe(df, use_container_width=True)

    st.markdown("---")
    st.subheader("Chat with your Expenses Agent")
    
    # Display chat messages from history on app rerun
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Accept user input
    if prompt := st.chat_input("Ask for a deep analysis of your monthly spend..."):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Display user message in chat message container
        with st.chat_message("user"):
            st.markdown(prompt)

        # Display assistant response in chat message container
        with st.chat_message("assistant"):
            if not api_key:
                st.error("Please configure your Gemini API Key in the sidebar first.")
            else:
                message_placeholder = st.empty()
                with st.spinner("Analyzing your expenses..."):
                    try:
                        # Prepare context
                        # Convert dataframe to a string representation for context
                        # If df is too large, sample it or aggregate it
                        context_df = df.head(100) # limit to 100 rows to fit in prompt easily
                        csv_data = context_df.to_csv(index=False)
                        
                        system_instruction = f"""
You are a highly intelligent financial advisor and data analyst agent.
You have been provided with the user's monthly expense data in CSV format below.
Your job is to provide deep, insightful analysis of this data.
Be clear, professional, and visually structured (use bullet points, bold text).
If the user asks for a 'deep analysis', summarize the total spend, categorize the spending, identify any trends or anomalies, and provide actionable financial advice based on the data.
                        
Here is the data context (first 100 rows):
{csv_data}
"""
                        
                        model = genai.GenerativeModel('gemini-1.5-pro-latest')
                        
                        # We build the prompt including the user's message
                        full_prompt = f"{system_instruction}\n\nUser Question: {prompt}"
                        
                        response = model.generate_content(full_prompt)
                        
                        full_response = response.text
                        message_placeholder.markdown(full_response)
                        
                        # Add assistant response to chat history
                        st.session_state.messages.append({"role": "assistant", "content": full_response})
                    except Exception as e:
                        st.error(f"Error communicating with AI: {e}")

else:
    st.info("👈 Please upload your expenses CSV or Excel file in the sidebar to begin.")
    
    # Show example format
    with st.expander("See example CSV format"):
        example_df = pd.DataFrame({
            "Date": ["2023-10-01", "2023-10-02"],
            "Category": ["Groceries", "Utilities"],
            "Amount": [150.50, 85.00],
            "Description": ["Supermarket run", "Electricity bill"]
        })
        st.dataframe(example_df, use_container_width=True)
