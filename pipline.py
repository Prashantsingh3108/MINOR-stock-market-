# Step 3: Pipeline
from agent import (
    build_search_agents,
    build_market_data_agent,
    build_reader_agents,
    writer_chain,
    critic_chain,
)


def banner(text: str):
    print("\n" + "=" * 60)
    print(text)
    print("=" * 60)


def run_research_pipeline(topic: str) -> dict:
    state = {}

    # Step 1 - web news (Tavily)
    banner("Step 1 - Search agent (Tavily) is working ...")
    search_result = build_search_agents().invoke({
        "messages": [("user", f"Find the latest stock market news about: {topic}")]
    })
    state["search_results"] = search_result["messages"][-1].content
    print("\nSearch result:\n", state["search_results"])

    # Step 2 - market data (Finnhub)
    banner("Step 2 - Market data agent (Finnhub) is working ...")
    data_result = build_market_data_agent().invoke({
        "messages": [("user", f"Get live prices and latest news data for: {topic}")]
    })
    state["market_data"] = data_result["messages"][-1].content
    print("\nMarket data:\n", state["market_data"])

    # Step 3 - reader (scrape best article)
    banner("Step 3 - Reader agent is scraping top resource ...")
    reader_result = build_reader_agents().invoke({
        "messages": [("user",
            f"Based on these search results about '{topic}', pick the most relevant URL "
            f"and scrape it for deeper content.\n\nSearch Results:\n{state['search_results'][:3000]}"
        )]
    })
    state["scraped_content"] = reader_result["messages"][-1].content
    print("\nScraped content:\n", state["scraped_content"])

    # Step 4 - writer
    banner("Step 4 - Writer is drafting the report ...")
    research_combined = (
        f"NEWS SEARCH RESULTS:\n{state['search_results']}\n\n"
        f"LIVE MARKET DATA (FINNHUB):\n{state['market_data']}\n\n"
        f"DETAILED SCRAPED CONTENT:\n{state['scraped_content']}"
    )
    state["report"] = writer_chain.invoke({"topic": topic, "research": research_combined})
    print("\nFinal Report:\n", state["report"])

    # Step 5 - critic
    banner("Step 5 - Critic is reviewing the report ...")
    state["feedback"] = critic_chain.invoke({"report": state["report"]})
    print("\nCritic report:\n", state["feedback"])

    return state


if __name__ == "__main__":
    topic = input("\nEnter a stock/market topic (e.g. 'Tesla stock today', 'Nifty 50 news'): ")
    result = run_research_pipeline(topic)

    with open("report.md", "w", encoding="utf-8") as f:
        f.write(result["report"] + "\n\n---\n\n" + result["feedback"])