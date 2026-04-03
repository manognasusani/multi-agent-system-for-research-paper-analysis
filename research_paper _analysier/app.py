import streamlit as st
import json
import re
import time
from pathlib import Path
import google.generativeai as genai
import pdfplumber

# ================= CONFIGURATION =================
# We use 1.5-flash for the best balance of speed and high free-tier limits
MODEL_NAME = "gemini-2.5-flash"

# ================= MODEL MANAGER (HACKATHON PROOF) =================
class ModelManager:
    def __init__(self, api_key):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(MODEL_NAME)

    def generate(self, prompt):
        """Generates content with built-in retry logic for Rate Limits (429)."""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # Small delay to stay under the Free Tier 15 RPM limit
                time.sleep(2) 
                response = self.model.generate_content(prompt)
                return response.text.strip()
            except Exception as e:
                if "429" in str(e) or "ResourceExhausted" in str(e):
                    if attempt < max_retries - 1:
                        st.warning(f"🚦 API Busy. Retrying in 5s... (Attempt {attempt+1}/3)")
                        time.sleep(5)
                        continue
                st.error(f"❌ Error: {str(e)}")
                return f"Error occurred during generation."

# ================= PDF TOOL =================
def extract_pdf_text(uploaded_file):
    try:
        with pdfplumber.open(uploaded_file) as pdf:
            # Extract first 10 pages to stay within token limits and maintain speed
            text = ""
            for page in pdf.pages[:10]:
                text += page.extract_text() or ""
        return text[:20000] # Cap text for safety
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
        return ""

# ================= UI LAYOUT =================
st.set_page_config(page_title="ResearchMind AI", layout="wide", page_icon="🔬")

# Custom CSS for a professional look
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    .stAlert { border-radius: 10px; }
    </style>
    """, unsafe_allow_html=True)

st.title("🔬 ResearchMind: Multi-Agent Analysis System")
st.caption("Developed for RCE Hackathon 2026 | Powered by Gemini Multi-Agent Orchestration")
st.markdown("---")

# Sidebar for Setup
with st.sidebar:
    st.header("🔑 Authentication")
    api_key = st.text_input("Enter Gemini API Key", type="password", help="Get your key from Google AI Studio")
    
    st.header("📄 Upload Document")
    uploaded_file = st.file_uploader("Choose a Research Paper (PDF)", type="pdf")
    
    st.divider()
    st.info("💡 **Winning Tip:** Our system uses 6 specialized agents: Reader, Summarizer, Keyword, Insight, Critic, and QA.")

# ================= EXECUTION LOGIC =================
if st.button("🚀 Run Multi-Agent Analysis") and uploaded_file and api_key:
    mm = ModelManager(api_key)
    
    # 1. Start Analysis
    with st.status("🤖 Agents are collaborating...", expanded=True) as status:
        
        # Agent 1: Reader
        st.write("📖 **Reader Agent** is parsing the document structure...")
        full_text = extract_pdf_text(uploaded_file)
        if not full_text:
            st.error("Could not extract text. Is the PDF empty or scanned?")
            st.stop()

        # Agent 2: Summarizer
        st.write("📝 **Summarizer Agent** is drafting the executive summary...")
        summary = mm.generate(f"Provide a 3-paragraph technical summary of this research: {full_text[:6000]}")

        # Agent 3: Keyword
        st.write("🏷️ **Keyword Agent** is indexing core concepts...")
        keywords = mm.generate(f"List the 8 most important technical keywords from this text: {full_text[:4000]}")

        # Agent 4: Insight
        st.write("💡 **Insight Agent** is identifying novel contributions...")
        insights = mm.generate(f"Based on this summary: {summary}, what are the 3 most unique contributions of this work?")

        # Agent 5: Critic (The Hallucination Filter)
        st.write("⚖️ **Critic Agent** is performing a peer review...")
        critic_check = mm.generate(f"Critically analyze this summary: {summary}. Compare it to the original snippets: {full_text[:3000]}. Find 2 potential limitations or gaps.")

        # Agent 6: QA
        st.write("❓ **QA Agent** is generating defense questions...")
        qa_defense = mm.generate(f"Generate 3 PhD-level questions that a judge might ask about this research: {summary}")

        status.update(label="✅ Analysis Complete!", state="complete", expanded=False)

    # ================= DISPLAYING THE RESULTS =================
    # Row 1
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("📌 Executive Summary")
        st.info(summary)
    with col2:
        st.subheader("🏷️ Keywords")
        st.success(keywords)

    st.divider()

    # Row 2
    col3, col4 = st.columns(2)
    with col3:
        st.subheader("💡 Key Insights & Contributions")
        st.markdown(insights)
    with col4:
        st.subheader("⚠️ Critic's Peer Review")
        st.warning(critic_check)

    st.divider()

    # Row 3
    st.subheader("🎓 Potential Viva/Defense Questions")
    st.write(qa_defense)

    # Download Option
    final_report = f"SUMMARY:\n{summary}\n\nKEYWORDS:\n{keywords}\n\nINSIGHTS:\n{insights}\n\nCRITIC:\n{critic_check}"
    st.download_button("📥 Download Full Agent Report", data=final_report, file_name="research_analysis.txt")

elif not uploaded_file:
    st.info("Please upload a PDF file to begin the analysis.")