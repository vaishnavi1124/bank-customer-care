# main_shopping_crewai.py
import os
import sys
import asyncio
import random
import inspect
from typing import Optional
from dotenv import load_dotenv
from crewai import Agent, Task, Crew
from crewai.llm import LLM
from crewai.tools import tool

# Import your MCP server (shopping DB)
from servers.bank_mcp_server import run_sql

load_dotenv()

# -------------------------------
# LLM Setup (Gemini)
# -------------------------------
llm = LLM(
    model="gemini/gemini-1.5-flash",
    api_key=os.getenv("GEMINI_API_KEY"),
)

# -------------------------------
# Retry helper
# -------------------------------
async def with_retry(func, *args, retries=3, **kwargs):
    for attempt in range(retries):
        try:
            if inspect.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        except Exception as e:
            if "UNAVAILABLE" in str(e) or "503" in str(e):
                if attempt < retries - 1:
                    wait = (2 ** attempt) + random.random()
                    print(f"⚠️ Retry {attempt+1}/{retries} after Gemini error: {e}. Waiting {wait:.2f}s")
                    await asyncio.sleep(wait)
                    continue
            raise

# -------------------------------
# Tools
# -------------------------------
@tool
def sql_tool(query: str) -> str:
    """Execute SQL queries on the shopping database."""
    return run_sql(query)



# -------------------------------
# Shopping Agent
# -------------------------------
shopping_agent = Agent(
    role="Shopping Agent",
    goal=(
        "You are a helpful shopping assistant. Your primary goal is to answer user queries "
        "about products, prices, features, or any other shopping-related information by using "
        "the SQL tool to query the shopping database. Always use the schema tool first if unsure "
        "about tables or columns."
    ),
    llm=llm,
    tools=[sql_tool],
    verbose=True,
)

# -------------------------------
# Task builder
# -------------------------------
def build_task(user_query: str) -> Task:
    return Task(
        description=f"Answer the following shopping-related query by generating and executing SQL queries: '{user_query}'",
        agent=shopping_agent,
        expected_output="A clear and factual response based only on the database query results."
    )

# -------------------------------
# Crew setup & main loop
# -------------------------------
async def main():
    print("✅ Connected to Shopping Database")
    print("✅ Shopping Agent Ready!\n")

    while True:
        query = input("💬 You: ")
        if query.lower() in ["exit", "quit"]:
            print("👋 Goodbye!")
            break

        task = build_task(query)
        crew = Crew(agents=[shopping_agent], tasks=[task], verbose=True)

        try:
            result = await with_retry(crew.kickoff_async)
            print(f"🤖 Bot: {result}\n")
        except Exception as e:
            print(f"❌ Error: {e}", file=sys.stderr)

if __name__ == "__main__":
    asyncio.run(main())
