# Step 2: Agents and chains
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
 
from tools import (
    web_search,
    scrape_url,
    symbol_lookup,
    get_stock_quote,
    get_company_news,
    get_market_news,
)
 
load_dotenv()
 
# Model setup (reads GROQ_API_KEY from .env)
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)
 
 
# Agent 1: web news search (Tavily)
def build_search_agents():
    return create_agent(
        model=llm,
        tools=[web_search],
        system_prompt="You are a financial news researcher. Use web_search to find the latest "
                      "stock market news. Always keep the URLs in your answer.",
    )
 
 
# Agent 2: market data (Finnhub)
def build_market_data_agent():
    return create_agent(
        model=llm,
        tools=[symbol_lookup, get_stock_quote, get_company_news, get_market_news],
        system_prompt="You are a market data analyst. Identify any companies/tickers in the topic "
                      "(use symbol_lookup if needed), then fetch live quotes and recent news with "
                      "your tools. If the topic is general, use get_market_news. "
                      "Report only data returned by tools; never invent prices.",
    )
 
 
# Agent 3: reader / scraper
def build_reader_agents():
    return create_agent(
        model=llm,
        tools=[scrape_url],
        system_prompt="You pick the single most relevant URL from the given results and scrape it "
                      "with scrape_url, then summarise the key facts.",
    )
 
 
# Writer chain
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert financial news writer. Write clear, structured, factual reports. "
               "Only use numbers that appear in the research provided."),
    ("human", """Write a detailed stock market news report on the topic below.
 
Topic: {topic}
 
Research Gathered:
{research}
 
Structure the report as:
- Introduction (market context)
- Live Market Data (prices/changes from Finnhub, if available)
- Key Findings (minimum 3 well-explained points)
- Risks / Outlook
- Conclusion
- Sources (list all URLs found in the research)
 
End with: "This is not financial advice."
Be detailed, factual and professional."""),
])
 
writer_chain = writer_prompt | llm | StrOutputParser()
 
# Critic chain
critic_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a sharp and constructive financial research critic. Be honest and specific."),
    ("human", """Review the report below and evaluate it strictly (accuracy, use of data, balance, sourcing).
 
Report:
{report}
 
Respond in this exact format:
 
Score: X/10
 
Strengths:
- ...
- ...
 
Areas to Improve:
- ...
- ...
 
One line verdict:
..."""),
])
 
critic_chain = critic_prompt | llm | StrOutputParser()