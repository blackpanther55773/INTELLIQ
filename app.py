import os
import streamlit as st

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

load_dotenv()

try:
    secrets = st.secrets
except Exception:
    secrets = {}

OPENAI_API_KEY = secrets.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
TAVILY_API_KEY = secrets.get("TAVILY_API_KEY") or os.getenv("TAVILY_API_KEY")

if not OPENAI_API_KEY:
    st.error("OPENAI_API_KEY is missing.")
    st.stop()

if not TAVILY_API_KEY:
    st.error("TAVILY_API_KEY is missing.")
    st.stop()

os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY

from tools import web_search, scrape_url

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    api_key=OPENAI_API_KEY,
    temperature=0.3,
    streaming=True
)

def first_agent():
    return create_agent(
        model=llm,
        tools=[web_search]
    )

def second_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url]
    )

writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are INTELLIQ, an expert AI research writer.
        Transform gathered research into accurate, structured,
        insightful and professional reports.
        Do not invent facts, statistics, quotations or sources.
        Clearly distinguish verified information from uncertainty.
        """
    ),
    (
        "human",
        """
        Write a detailed research report on the topic below.

        Topic:
        {topic}

        Research Gathered:
        {research}

        Structure the report as:

        1. Introduction
        2. Key Findings
           - At least four well-explained findings
        3. Relevant Visual References
           - Suggest relevant images or visual concepts.
        4. Conclusion
        5. Sources
           - List all source URLs available in the research.

        Make the report detailed, factual, readable and professional.
        Do not fabricate source URLs.
        """
    )
])

writer_chain = writer_prompt | llm | StrOutputParser()