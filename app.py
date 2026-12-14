from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()
from tools import web_search , scrape_url
llm = ChatOpenAI(model = "gpt-6-luna",reasoning_effort="none", temperature= 0.3, streaming= True)

def first_agent():
    
    return create_agent(
        model = llm,
        tools= [web_search]
    )
    
def second_agent():
    
    return create_agent(
        
        model= llm,
        tools=[scrape_url]
    )
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured and insightful reports."),
    ("human", """Write a detailed research report on the topic below.

Topic: {topic}

Research Gathered:
{research}

Structure the report as:
- Introduction
- Key Findings (minimum 4 well-explained points)
- relevant image with respect to the findings
- Conclusion
- Sources (list all URLs found in the research)

Be detailed, factual, accurate and professional."""),
])

writer_chain = writer_prompt | llm | StrOutputParser()

