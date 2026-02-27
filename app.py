
import streamlit as st
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
import PyPDF2
import io
from docx import Document
import re

load_dotenv()

def clean_response(text):
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    return text.strip()

def format_match_analysis(text):
    score = ""
    strengths = []
    gaps = []

    # Extract score
    score_match = re.search(r'MATCH SCORE[:\s]+(\d+/100)', text)
    if score_match:
        score = score_match.group(1)

    # Extract strengths block
    strengths_match = re.search(r'STRENGTHS[:\s]*(.*?)SKILL GAPS', text, re.DOTALL)
    if strengths_match:
        strengths_text = strengths_match.group(1)
        # Only split on lines that START with - or *
        for line in strengths_text.split("\n"):
            line = line.strip()
            if line.startswith("-") or line.startswith("*"):
                clean = line.lstrip("-* ").strip()
                if clean:
                    strengths.append(clean)

    # Extract gaps block
    gaps_match = re.search(r'SKILL GAPS[:\s]*(.*?)$', text, re.DOTALL)
    if gaps_match:
        gaps_text = gaps_match.group(1)
        for line in gaps_text.split("\n"):
            line = line.strip()
            if line.startswith("-") or line.startswith("*"):
                clean = line.lstrip("-* ").strip()
                if clean:
                    gaps.append(clean)

    return score, strengths, gaps

st.set_page_config(page_title="Vibhor's AI Job Application Agent", layout="wide")
st.title("Vibhor's AI Job Application Agent")
st.write("Upload your CV and paste a job description to get a full application package in seconds!")

llm = ChatGroq(model="qwen/qwen3-32b", temperature=0)

job_description = st.text_area("Paste the Job Description here:", height=200)

st.subheader("Upload your CV")
cv_file = st.file_uploader("Upload your CV (PDF or Word)", type=["pdf", "docx"])
cv_text = ""

if cv_file is not None:
    cv_bytes = cv_file.read()
    if cv_file.name.endswith(".pdf"):
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(cv_bytes))
        for page in pdf_reader.pages:
            cv_text += page.extract_text()
    elif cv_file.name.endswith(".docx"):
        doc = Document(io.BytesIO(cv_bytes))
        for para in doc.paragraphs:
            cv_text += para.text + "\n"
    st.success("CV uploaded successfully!")

if st.button("Generate My Application Package"):
    if job_description and cv_text:

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            with st.spinner("Analyzing your CV match..."):
                match_prompt = f"Analyze how well this CV matches the job description. Give a match score out of 100, list top 3 strengths and top 3 skill gaps. Do not include any reasoning or thinking. Job Description: {job_description} CV: {cv_text} Format your response EXACTLY like this with each item on its own new line starting with a dash: MATCH SCORE: X/100 STRENGTHS: - strength 1 - strength 2 - strength 3 SKILL GAPS: - gap 1 - gap 2 - gap 3"
                match_result = clean_response(llm.invoke([HumanMessage(content=match_prompt)]).content)
                score, strengths, gaps = format_match_analysis(match_result)

                st.markdown("### Match Analysis")
                st.metric(label="Match Score", value=score)

                st.markdown("**Strengths**")
                for s in strengths:
                    st.success(f"+ {s}")

                st.markdown("**Skill Gaps**")
                for g in gaps:
                    st.error(f"- {g}")

        with col2:
            with st.spinner("Rewriting your CV bullets..."):
                cv_prompt = f"Rewrite the work experience bullet points from this CV to better match the job description. Keep the same facts but use keywords and language from the job description. Only return the rewritten bullet points, nothing else. No reasoning or thinking. Job Description: {job_description} CV: {cv_text}"
                cv_result = clean_response(llm.invoke([HumanMessage(content=cv_prompt)]).content)
                st.markdown("### Rewritten CV Bullets")
                for line in cv_result.split("\n"):
                    if line.strip():
                        st.write(line.strip())

        st.divider()

        with st.spinner("Writing your cover letter..."):
            cover_prompt = f"Write a professional cover letter for this job in 3 paragraphs. Use specific details from the CV and job description. No generic phrases. Return only the cover letter, no reasoning or thinking. Job Description: {job_description} CV: {cv_text}"
            cover_result = clean_response(llm.invoke([HumanMessage(content=cover_prompt)]).content)
            st.markdown("### Cover Letter")
            for para in cover_result.split("\n"):
                if para.strip():
                    st.write(para.strip())

        st.divider()

        with st.spinner("Researching the company..."):
            company_prompt = f"Extract only the company name from this job description. Return just the company name, nothing else, no punctuation. Job Description: {job_description}"
            company_name = clean_response(llm.invoke([HumanMessage(content=company_prompt)]).content).strip()
            st.caption(f"Researching: {company_name}")

            from langchain_community.tools import DuckDuckGoSearchRun
            search = DuckDuckGoSearchRun()
            search_result = search.run(f"{company_name} company culture mission values news 2025")
            research_prompt = f"Based on this search result, give exactly 3 key insights about {company_name} that would be useful for a job interview. Be specific and concise. No reasoning or thinking tags. Format as 3 numbered points. Search Result: {search_result}"
            research_result = clean_response(llm.invoke([HumanMessage(content=research_prompt)]).content)
            st.markdown("### Company Research")
            for line in research_result.split("\n"):
                if line.strip():
                    st.warning(line.strip())

        st.divider()
        st.balloons()
        st.success("Your full application package is ready! Good luck Vibhor!")

    elif not cv_text:
        st.warning("Please upload your CV first!")
    else:
        st.warning("Please fill in the Job Description!")
