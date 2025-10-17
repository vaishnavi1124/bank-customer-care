# # main_crewai.py
# import os
# import sys
# import time
# import random
# import asyncio
# import inspect
# from dotenv import load_dotenv

# # CrewAI imports
# from crewai import Agent, Task, Crew
# from crewai.llm import LLM
# from crewai.tools import tool

# # Import prompts
# from prompts import AGENT_SYSTEM_MESSAGES

# # ✅ Unified import from bank_mcp_server (DB + RAG + Browser + Forms)
# from servers.bank_mcp_server import run_sql, get_schema, search_policy, browse_icici, download_form_tool
# from dotenv import load_dotenv
# import os

# load_dotenv()

# assert os.getenv("PINECONE_API_KEY") is not None, "Missing PINECONE_API_KEY"
# assert os.getenv("PINECONE_INDEX") is not None, "Missing PINECONE_INDEX"
# assert os.getenv("GEMINI_API_KEY") is not None, "Missing GEMINI_API_KEY"
# # -------------------------------
# # LLM (Gemini via CrewAI + LiteLLM)
# # -------------------------------
# llm = LLM(
#     model="gemini/gemini-2.5-flash",
#     api_key=os.getenv("GEMINI_API_KEY"),
# )

# # -------------------------------
# # Retry helper
# # -------------------------------
# async def with_retry(func, *args, retries=3, **kwargs):
#     """Retry sync/async calls on transient Gemini errors (503, UNAVAILABLE)."""
#     for attempt in range(retries):
#         try:
#             if inspect.iscoroutinefunction(func):
#                 return await func(*args, **kwargs)
#             else:
#                 return func(*args, **kwargs)
#         except Exception as e:
#             if "UNAVAILABLE" in str(e) or "503" in str(e):
#                 if attempt < retries - 1:
#                     wait = (2 ** attempt) + random.random()
#                     print(f"⚠️ Retry {attempt+1}/{retries} after Gemini error: {e}. Waiting {wait:.2f}s")
#                     await asyncio.sleep(wait)
#                     continue
#             raise

# # -------------------------------
# # Wrapping DB + RAG + Browser + Form Tools
# # -------------------------------
# @tool
# def sql_tool(query: str) -> str:
#     """Run a SQL query against bank_service DB (returns raw DB output only)."""
#     print(f"🔎 Running SQL: {query}", file=sys.stderr)
#     result = run_sql(query)
#     return f"[SQL_RESULT]\n{result}\n[/SQL_RESULT]"

# @tool
# def schema_tool() -> str:
#     """Get the current MySQL database schema (tables and columns)."""
#     result = get_schema()
#     return f"[SCHEMA_RESULT]\n{result}\n[/SCHEMA_RESULT]"

# @tool
# def rag_tool(query: str) -> str:
#     """Search policy docs from vector DB (returns raw doc content only)."""
#     print(f"📄 Searching RAG for: {query}", file=sys.stderr)
#     result = search_policy(query)
#     return f"[RAG_RESULT]\n{result}\n[/RAG_RESULT]"

# @tool
# def browser_tool(query: str) -> str:
#     """Browse the ICICI website and fetch page content based on mapped paths."""
#     print(f"🌐 Browsing ICICI for: {query}", file=sys.stderr)
#     result = browse_icici(query)
#     return f"[BROWSER_RESULT]\n{result}\n[/BROWSER_RESULT]"

# @tool
# def form_tool(product: str) -> str:
#     """Download ICICI form (PDF) for a given product."""
#     print(f"📥 Downloading ICICI form for: {product}", file=sys.stderr)
#     result = download_form_tool(product)
#     return f"[FORM_RESULT]\n{result}\n[/FORM_RESULT]"

# # -------------------------------
# # Agents
# # -------------------------------
# customer_care_agent = Agent(
#     role="Customer Care Agent",
#     goal="Answer customer care queries using DB and RAG. NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["customer_care"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool],
#     verbose=True,
# )

# manager_agent = Agent(
#     role="Manager Agent",
#     goal="Handle account operations, approvals, trade financing. NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["manager"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool],
#     verbose=True,
# )

# finance_agent = Agent(
#     role="Finance Adviser Agent",
#     goal="Advise on loans, investments, forex, and wealth. NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["finance_adviser"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool],
#     verbose=True,
# )

# browser_agent = Agent(
#     role="Browser Agent",
#     goal="Browse ICICI website and download forms when needed.",
#     backstory=AGENT_SYSTEM_MESSAGES["browser"],
#     llm=llm,
#     tools=[browser_tool, form_tool],
#     verbose=True,
# )

# router_agent = Agent(
#     role="Router Agent",
#     goal="Route queries to correct bank agent(s). NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["router"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool, browser_tool, form_tool],
#     verbose=True,
# )

# # -------------------------------
# # Define Dynamic Task
# # -------------------------------
# def build_task(user_query: str, customer_id: int) -> Task:
#     return Task(
#         description=f"""
# User ID: {customer_id}
# User asked: {user_query}

# Rules:
# - For banking queries: DO NOT invent any values. Only use content inside [SQL_RESULT] or [RAG_RESULT].
# - For ICICI browsing queries: Always call browser_tool with the correct ICICI website path.
# - Summarize only useful sections (features, eligibility, benefits, charges).
# - Use form_tool when user asks to download an official form (PDF).
# - If nothing is found, say "No record found" or "No information available".
# """,
#         agent=router_agent,
#         expected_output="Final answer based ONLY on SQL_RESULT, RAG_RESULT, BROWSER_RESULT or FORM_RESULT."
#     )


# # -------------------------------
# # Crew Setup
# # -------------------------------
# crew = Crew(
#     agents=[router_agent, customer_care_agent, manager_agent, finance_agent, browser_agent],
#     tasks=[],
#     verbose=True,
# )

# # -------------------------------
# # Main loop
# # -------------------------------
# async def main():
#     print("✅ Connected to MySQL")
#     print("✅ CrewAI Bank Chatbot (DB + RAG + Browser) Ready!\n")

#     customer_id = int(input("🔑 Enter your Customer ID: "))

#     while True:
#         query = input("💬 You: ")
#         if query.lower() in ["exit", "quit"]:
#             print("👋 Goodbye!")
#             break

#         task = build_task(query, customer_id)   # ✅ PASS customer_id
#         crew.tasks = [task]

#         try:
#             result = await with_retry(crew.kickoff_async, {"input": query, "customer_id": customer_id})
#             print(f"🤖 Bot: {result}\n")
#         except Exception as e:
#             print(f"❌ Error: {e}", file=sys.stderr)


# if __name__ == "__main__":
#     asyncio.run(main())


# # main_crewai.py
# import os
# import sys
# import time
# import random
# import asyncio
# import inspect
# from dotenv import load_dotenv

# # CrewAI imports
# from crewai import Agent, Task, Crew
# from crewai.llm import LLM
# from crewai.tools import tool

# # Import prompts
# from prompts import AGENT_SYSTEM_MESSAGES

# # ✅ Unified import from bank_mcp_server (DB + RAG + Browser + Forms)
# from servers.bank_mcp_server import run_sql, get_schema, search_policy, browse_icici, download_form_tool

# load_dotenv()

# # ✅ Environment validation
# assert os.getenv("PINECONE_API_KEY") is not None, "Missing PINECONE_API_KEY"
# assert os.getenv("PINECONE_INDEX") is not None, "Missing PINECONE_INDEX"
# assert os.getenv("GEMINI_API_KEY") is not None, "Missing GEMINI_API_KEY"

# # -------------------------------
# # LLM (Gemini via CrewAI + LiteLLM)
# # -------------------------------
# llm = LLM(
#     model="gemini/gemini-2.5-flash",
#     api_key=os.getenv("GEMINI_API_KEY"),
# )

# # -------------------------------
# # Retry helper
# # -------------------------------
# async def with_retry(func, *args, retries=3, **kwargs):
#     """Retry sync/async calls on transient Gemini errors (503, UNAVAILABLE)."""
#     for attempt in range(retries):
#         try:
#             if inspect.iscoroutinefunction(func):
#                 return await func(*args, **kwargs)
#             else:
#                 return func(*args, **kwargs)
#         except Exception as e:
#             if "UNAVAILABLE" in str(e) or "503" in str(e):
#                 if attempt < retries - 1:
#                     wait = (2 ** attempt) + random.random()
#                     print(f"⚠️ Retry {attempt+1}/{retries} after Gemini error: {e}. Waiting {wait:.2f}s")
#                     await asyncio.sleep(wait)
#                     continue
#             raise

# # -------------------------------
# # Tool Wrappers
# # -------------------------------
# @tool
# def sql_tool(query: str) -> str:
#     """Run a SQL query against bank_service DB (returns raw DB output only)."""
#     print(f"🔎 Running SQL: {query}", file=sys.stderr)
#     result = run_sql(query)
#     return f"[SQL_RESULT]\n{result}\n[/SQL_RESULT]"

# @tool
# def schema_tool() -> str:
#     """Get the current MySQL database schema (tables and columns)."""
#     result = get_schema()
#     return f"[SCHEMA_RESULT]\n{result}\n[/SCHEMA_RESULT]"

# @tool
# def rag_tool(query: str) -> str:
#     """Search policy docs from vector DB (returns raw doc content only)."""
#     print(f"📄 Searching RAG for: {query}", file=sys.stderr)
#     result = search_policy(query)
#     return f"[RAG_RESULT]\n{result}\n[/RAG_RESULT]"

# @tool
# def browser_tool(query: str) -> str:
#     """Browse the ICICI website and fetch page content based on mapped paths."""
#     print(f"🌐 Browsing ICICI for: {query}", file=sys.stderr)
#     result = browse_icici(query)
#     return f"[BROWSER_RESULT]\n{result}\n[/BROWSER_RESULT]"

# @tool
# def form_tool(product: str) -> str:
#     """Download ICICI form (PDF) for a given product."""
#     print(f"📥 Downloading ICICI form for: {product}", file=sys.stderr)
#     result = download_form_tool(product)
#     return f"[FORM_RESULT]\n{result}\n[/FORM_RESULT]"

# # -------------------------------
# # Agents
# # -------------------------------
# customer_care_agent = Agent(
#     role="Customer Care Agent",
#     goal="Answer customer care queries using DB and RAG. NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["customer_care"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool],
#     verbose=True,
# )

# manager_agent = Agent(
#     role="Manager Agent",
#     goal="Handle account operations, approvals, trade financing. NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["manager"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool],
#     verbose=True,
# )

# finance_agent = Agent(
#     role="Finance Adviser Agent",
#     goal="Advise on loans, investments, forex, and wealth. NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["finance_adviser"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool],
#     verbose=True,
# )

# browser_agent = Agent(
#     role="Browser Agent",
#     goal="Browse ICICI website and download forms when needed.",
#     backstory=AGENT_SYSTEM_MESSAGES["browser"],
#     llm=llm,
#     tools=[browser_tool, form_tool],
#     verbose=True,
# )

# router_agent = Agent(
#     role="Router Agent",
#     goal="Route queries to correct bank agent(s). NEVER invent answers.",
#     backstory=AGENT_SYSTEM_MESSAGES["router"],
#     llm=llm,
#     tools=[sql_tool, schema_tool, rag_tool, browser_tool, form_tool],
#     verbose=True,
# )

# # -------------------------------
# # Dynamic Task Builder
# # -------------------------------
# def build_task(user_query: str, customer_id: int) -> Task:
#     return Task(
#         description=f"""
# User ID: {customer_id}
# User asked: {user_query}

# Rules:
# - For banking queries: DO NOT invent any values. Only use content inside [SQL_RESULT] or [RAG_RESULT].
# - For ICICI browsing queries: Always call browser_tool with the correct ICICI website path.
# - Summarize only useful sections (features, eligibility, benefits, charges).
# - Use form_tool when user asks to download an official form (PDF).
# - If nothing is found, say "No record found" or "No information available".
# """,
#         agent=router_agent,
#         expected_output="Final answer based ONLY on SQL_RESULT, RAG_RESULT, BROWSER_RESULT or FORM_RESULT."
#     )

# # -------------------------------
# # Crew Setup
# # -------------------------------
# crew = Crew(
#     agents=[router_agent, customer_care_agent, manager_agent, finance_agent, browser_agent],
#     tasks=[],
#     verbose=True,
# )

# # -------------------------------
# # Main Execution Loop
# # -------------------------------
# async def main():
#     print("✅ Connected to MySQL")
#     print("✅ CrewAI Bank Chatbot (DB + RAG + Browser) Ready!\n")

#     customer_id = int(input("🔑 Enter your Customer ID: "))

#     while True:
#         query = input("💬 You: ")
#         if query.lower() in ["exit", "quit"]:
#             print("👋 Goodbye!")
#             break

#         task = build_task(query, customer_id)
#         crew.tasks = [task]

#         try:
#             result = await with_retry(crew.kickoff_async, {"input": query, "customer_id": customer_id})
            
#             routed_response = str(result).strip()  # ✅ Use string conversion

#             if routed_response == "Customer Care Agent":
#                 print("🔁 Routed to Customer Care Agent")
#                 customer_task = Task(
#                     description=f"""Customer ID: {customer_id}
# Original query: {query}

# Please respond using only SQL and RAG tools. Do not invent any information.
# """,
#                     agent=customer_care_agent,
#                     expected_output="Answer strictly based on available data. Avoid assumptions."
#                 )
#                 crew.tasks = [customer_task]
#                 final_result = await with_retry(crew.kickoff_async, {"input": query, "customer_id": customer_id})
#                 print(f"🤖 Bot: {str(final_result).strip()}\n")  # ✅ Final output

#             else:
#                 print(f"🤖 Bot: {routed_response}\n")

#         except Exception as e:
#             print(f"❌ Error: {e}", file=sys.stderr)



# # Entry point
# if __name__ == "__main__":
#     asyncio.run(main())



# main_crewai.py
import os
import sys
import time
import random
import asyncio
import inspect
from dotenv import load_dotenv
 
# CrewAI imports
from crewai import Agent, Task, Crew
from crewai.llm import LLM
from crewai.tools import tool
 
# Import prompts
from prompts import AGENT_SYSTEM_MESSAGES
 
# ✅ Unified import from bank_mcp_server (DB + RAG + Browser + Download Tool)
from servers.bank_mcp_server import run_sql, get_schema, search_policy, browse_icici, download_form_tool
 
load_dotenv()
 
# -------------------------------
# LLM (Gemini via CrewAI + LiteLLM)
# -------------------------------
llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=os.getenv("GEMINI_API_KEY"),
)
 
# -------------------------------
# Retry helper
# -------------------------------
async def with_retry(func, *args, retries=3, **kwargs):
    """Retry sync/async calls on transient Gemini errors (503, UNAVAILABLE)."""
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
# Wrapping DB + RAG + Browser Tools
# -------------------------------
@tool
def sql_tool(query: str) -> str:
    """Run a SQL query against bank_service DB (returns raw DB output only)."""
    print(f"🔎 Running SQL: {query}", file=sys.stderr)
    result = run_sql(query)
    return f"[SQL_RESULT]\n{result}\n[/SQL_RESULT]"
 
@tool
def schema_tool() -> str:
    """Get the current MySQL database schema (tables and columns)."""
    result = get_schema()
    return f"[SCHEMA_RESULT]\n{result}\n[/SCHEMA_RESULT]"
 
@tool
def rag_tool(query: str) -> str:
    """Search policy docs from vector DB (returns raw doc content only)."""
    print(f"📄 Searching RAG for: {query}", file=sys.stderr)
    result = search_policy(query)
    return f"[RAG_RESULT]\n{result}\n[/RAG_RESULT]"
 
@tool
def browser_tool(query: str) -> str:
    """Browse the ICICI website and fetch page content or forms dynamically."""
    print(f"🌐 Browsing ICICI for: {query}", file=sys.stderr)
    result = browse_icici(query)
    return f"[BROWSER_RESULT]\n{result}\n[/BROWSER_RESULT]"
 
@tool
def form_download_tool(url: str) -> str:
    """Download ICICI application forms and save to local system."""
    print(f"⬇️ Downloading form from: {url}", file=sys.stderr)
    result = download_form_tool(url)
    return f"[DOWNLOAD_RESULT]\n{result}\n[/DOWNLOAD_RESULT]"
 
# -------------------------------
# Agents
# -------------------------------
customer_care_agent = Agent(
    role="Customer Care Agent",
    goal="Answer customer care queries using DB and RAG. NEVER invent answers.",
    backstory=AGENT_SYSTEM_MESSAGES["customer_care"],
    llm=llm,
    tools=[sql_tool, schema_tool, rag_tool],
    verbose=True,
)
 
manager_agent = Agent(
    role="Manager Agent",
    goal="Handle account operations, approvals, trade financing. NEVER invent answers.",
    backstory=AGENT_SYSTEM_MESSAGES["manager"],
    llm=llm,
    tools=[sql_tool, schema_tool, rag_tool],
    verbose=True,
)
 
finance_agent = Agent(
    role="Finance Adviser Agent",
    goal="Advise on loans, investments, forex, and wealth. NEVER invent answers.",
    backstory=AGENT_SYSTEM_MESSAGES["finance_adviser"],
    llm=llm,
    tools=[sql_tool, schema_tool, rag_tool],
    verbose=True,
)
 
browser_agent = Agent(
    role="Browser Agent",
    goal="Browse ICICI website and download forms when needed.",
    backstory=AGENT_SYSTEM_MESSAGES["browser"],
    llm=llm,
    tools=[browser_tool, form_download_tool],
    verbose=True,
)
 
router_agent = Agent(
    role="Router Agent",
    goal="Route queries to correct bank agent(s). NEVER invent answers.",
    backstory=AGENT_SYSTEM_MESSAGES["router"],
    llm=llm,
    tools=[sql_tool, schema_tool, rag_tool, browser_tool, form_download_tool],
    verbose=True,
)
 
# -------------------------------
# Define Dynamic Task
# -------------------------------
def build_task(user_query: str, customer_id: int = None) -> Task:
    return Task(
        description=f"""
User asked: {user_query}
Customer ID: {customer_id}
 
Rules:
- For banking queries: DO NOT invent any values. Only use content inside [SQL_RESULT] or [RAG_RESULT].
- For ICICI browsing queries: Always call browser_tool with the correct ICICI website path.
- If the query mentions "withdrawal" or "premature withdrawal", ALWAYS use browser_tool (skip DB and RAG).
- If the query asks for a form (application, opening, PDF), ALWAYS use browser_tool first.
  If a valid form link is found, call form_download_tool with that link to download it.
- Summarize only useful sections (features, eligibility, benefits, charges, documents).
- If nothing is found, say "No record found" or "No information available".
""",
        agent=router_agent,
        expected_output="Final answer based ONLY on SQL_RESULT, RAG_RESULT, BROWSER_RESULT, or DOWNLOAD_RESULT."
    )
 
# -------------------------------
# Crew Setup
# -------------------------------
crew = Crew(
    agents=[router_agent, customer_care_agent, manager_agent, finance_agent, browser_agent],
    tasks=[],
    verbose=True,
)
 
# -------------------------------
# Main loop
# -------------------------------
async def main():
    print("✅ Connected to MySQL")
    print("✅ CrewAI Bank Chatbot (DB + RAG + Browser + Download) Ready!\n")
 
    while True:
        try:
            customer_id = input("👤 Enter Customer ID: ")
            customer_id = int(customer_id) if customer_id.isdigit() else 0
        except Exception:
            customer_id = 0
 
        query = input("💬 You: ")
        if query.lower() in ["exit", "quit"]:
            print("👋 Goodbye!")
            break
 
        task = build_task(query, customer_id=customer_id)
        crew.tasks = [task]
 
        try:
            result = await with_retry(
                crew.kickoff_async,
                {"input": query, "customer_id": customer_id}
            )
            print(f"🤖 Bot: {result}\n")
        except Exception as e:
            print(f"❌ Error: {e}", file=sys.stderr)
 
if __name__ == "__main__":
    asyncio.run(main())
 