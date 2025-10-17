# import sys, os, traceback, re, requests
# from dotenv import load_dotenv
# from bs4 import BeautifulSoup

# import mysql.connector
# from mcp.server.fastmcp import FastMCP
# from langchain_pinecone import PineconeVectorStore
# from langchain_google_genai import GoogleGenerativeAIEmbeddings
# from pinecone import Pinecone, ServerlessSpec

# # -------------------------------
# # Load env
# # -------------------------------
# load_dotenv()
# PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
# INDEX_NAME = os.getenv("PINECONE_INDEX", "customer-care")
# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# mcp = FastMCP("Bank-MCP-Server")

# BASE_URL = "https://www.icicibank.com"

# # -------------------------------
# # Path Mapper
# # -------------------------------
# PATH_MAPPER = {
#     "current account": "/business-banking/current-account",
#     "savings account": "/personal-banking/accounts/savings-account",
#     "home loan": "/personal-banking/loans/home-loan",
#     "personal loan": "/personal-banking/loans/personal-loan",
#     "car loan": "/personal-banking/loans/car-loan",
#     "fixed deposit": "/personal-banking/deposits/fixed-deposit",
#     "recurring deposit": "/personal-banking/deposits/recurring-deposit",
#     "credit card": "/personal-banking/cards/credit-card",
# }

# # -------------------------------
# # Database Connection
# # -------------------------------
# conn, cursor = None, None
# try:
#     conn = mysql.connector.connect(
#         host="localhost",
#         user="root",       # change if needed
#         password="root",   # change if needed
#         database="bank_service"
#     )
#     cursor = conn.cursor(dictionary=True)
#     print("✅ Connected to MySQL (bank_service)", file=sys.stderr, flush=True)
# except Exception as e:
#     print(f"❌ Could not connect to MySQL: {e}", file=sys.stderr, flush=True)

# # -------------------------------
# # Vectorstore (Pinecone + Gemini Embeddings)
# # -------------------------------
# vectorstore = None
# try:
#     pc = Pinecone(api_key=PINECONE_API_KEY)

#     if INDEX_NAME not in pc.list_indexes().names():
#         print(f"⚠️ Index '{INDEX_NAME}' not found. Creating...", file=sys.stderr, flush=True)
#         pc.create_index(
#             name=INDEX_NAME,
#             spec=ServerlessSpec(cloud="aws", region="us-east-1"),
#             dimension=768,
#             metric="cosine"
#         )
#         print(f"✅ Index '{INDEX_NAME}' created.", file=sys.stderr, flush=True)

#     embeddings = GoogleGenerativeAIEmbeddings(
#         model="models/embedding-001",
#         google_api_key=GEMINI_API_KEY
#     )

#     vectorstore = PineconeVectorStore(
#         index_name=INDEX_NAME,
#         embedding=embeddings,
#         pinecone_api_key=PINECONE_API_KEY
#     )

#     print("✅ Connected to Pinecone + Gemini embeddings", file=sys.stderr, flush=True)

# except Exception as e:
#     print("❌ Vectorstore init failed:", str(e), file=sys.stderr, flush=True)
#     traceback.print_exc(file=sys.stderr)

# # -------------------------------
# # Browser Tool
# # -------------------------------
# @mcp.tool()
# def browse_icici(query: str) -> str:
#     """Browse ICICI website and return cleaned feature-level content."""
#     try:
#         path = None
#         for key, mapped in PATH_MAPPER.items():
#             if key in query.lower():
#                 path = mapped
#                 break

#         if not path:
#             return f"⚠️ No direct mapping for query '{query}', fetching homepage"

#         url = BASE_URL + path
#         print(f"🌐 Mapped query '{query}' → {url}", file=sys.stderr)

#         r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
#         r.raise_for_status()
#         soup = BeautifulSoup(r.text, "html.parser")

#         sections = []
#         for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
#             text = tag.get_text(" ", strip=True)
#             if any(word in text.lower() for word in ["feature", "benefit", "eligibility", "charge", "document"]):
#                 sections.append(text)

#         if not sections:
#             return "No information available"

#         return "\n".join(sections[:20])

#     except Exception as e:
#         return f"❌ Error browsing ICICI: {e}"

# # -------------------------------
# # Fixed Form Download Tool
# # -------------------------------
# @mcp.tool()
# def download_form_tool(product: str) -> str:
#     """Download the official ICICI form (PDF) for a given product like 'home loan', 'savings account'."""
#     if product not in PATH_MAPPER:
#         return f"❌ No known form path for {product}."

#     url = BASE_URL + PATH_MAPPER[product]
#     try:
#         r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
#         r.raise_for_status()
#         soup = BeautifulSoup(r.text, "html.parser")

#         # Step 1: Normal .pdf links
#         pdf_links = [a["href"] for a in soup.find_all("a", href=True) if ".pdf" in a["href"].lower()]

#         # Step 2: Fallback to forms repo links
#         if not pdf_links:
#             alt_links = [
#                 a["href"] for a in soup.find_all("a", href=True)
#                 if "icicibank" in a["href"] and "form" in a["href"].lower() and ".pdf" in a["href"].lower()
#             ]
#             pdf_links.extend(alt_links)

#         if not pdf_links:
#             return f"⚠️ No downloadable form found for {product} on {url}"

#         pdf_url = pdf_links[0]
#         if not pdf_url.startswith("http"):
#             pdf_url = BASE_URL + pdf_url

#         filename = f"{product.replace(' ', '_')}_form.pdf"
#         filepath = os.path.join(os.getcwd(), filename)

#         pdf_data = requests.get(pdf_url, headers={"User-Agent": "Mozilla/5.0"}).content
#         with open(filepath, "wb") as f:
#             f.write(pdf_data)

#         return f"✅ Form downloaded for {product}: {filepath}"
#     except Exception as e:
#         return f"❌ Error downloading form for {product}: {e}"

# # -------------------------------
# # DB Tools
# # -------------------------------
# @mcp.tool()
# def run_sql(query: str) -> str:
#     """Run a SQL query dynamically against the bank_service database."""
#     if cursor is None:
#         return "⚠️ Database connection not available. Please check MySQL."
#     try:
#         cursor.execute(query)
#         if cursor.description:  # SELECT
#             rows = cursor.fetchall()
#             if not rows:
#                 return "No results found."
#             headers = rows[0].keys()
#             output = " | ".join(headers) + "\n"
#             output += "\n".join(" | ".join(str(v) for v in r.values()) for r in rows)
#             return output
#         else:  # INSERT/UPDATE/DELETE
#             conn.commit()
#             return f"✅ Query executed. Rows affected: {cursor.rowcount}"
#     except Exception as e:
#         return f"❌ SQL Error: {str(e)}"

# @mcp.tool()
# def get_schema() -> str:
#     """Fetch database schema (tables + columns) from bank_service."""
#     if cursor is None:
#         return "⚠️ Database connection not available. Please check MySQL."
#     try:
#         cursor.execute("SHOW TABLES;")
#         tables = [row[f"Tables_in_{conn.database}"] for row in cursor.fetchall()]
#         schema_info = []
#         for table in tables:
#             cursor.execute(f"DESCRIBE {table};")
#             cols = cursor.fetchall()
#             schema_info.append(
#                 f"Table: {table}\n" +
#                 "\n".join([f"  {col['Field']} {col['Type']}" for col in cols])
#             )
#         return "\n\n".join(schema_info)
#     except Exception as e:
#         return f"❌ Error fetching schema: {str(e)}"

# # -------------------------------
# # RAG Tool
# # -------------------------------
# @mcp.tool()
# def search_policy(query: str) -> str:
#     """Search bank policy documents for relevant content."""
#     if vectorstore is None:
#         return "⚠️ Vectorstore not initialized."
#     try:
#         results = vectorstore.similarity_search(query, k=3)
#         if not results:
#             return "No policies found."
#         return "\n\n".join([doc.page_content for doc in results])
#     except Exception as e:
#         return f"❌ Error searching policies: {str(e)}"

# # -------------------------------
# # Start MCP
# # -------------------------------
# if __name__ == "__main__":
#     print("✅ Bank MCP Server (DB + RAG + Browser) started... waiting for requests", flush=True)
#     mcp.run("stdio")


# bank_mcp_server.py
import sys, os, traceback, re, requests
from dotenv import load_dotenv
from bs4 import BeautifulSoup
 
import mysql.connector
from mcp.server.fastmcp import FastMCP
from langchain_pinecone import PineconeVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pinecone import Pinecone, ServerlessSpec
 
# -------------------------------
# Load env
# -------------------------------
load_dotenv()
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX", "customer-care")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
 
mcp = FastMCP("Bank-MCP-Server")
 
BASE_URL = "https://www.icicibank.com"
DOWNLOAD_DIR = os.path.join(os.getcwd(), "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
 
# -------------------------------
# Path Mapper
# -------------------------------
PATH_MAPPER = {
    "current account": "/business-banking/current-account",
    "savings account": "/personal-banking/accounts/savings-account",
    "home loan": "/personal-banking/loans/home-loan",
    "personal loan": "/personal-banking/loans/personal-loan",
    "car loan": "/personal-banking/loans/car-loan",
    "fixed deposit": "/personal-banking/deposits/fixed-deposit",
    "fd premature withdrawal": "/personal-banking/deposits/fixed-deposit",   # ✅ added
    "recurring deposit": "/personal-banking/deposits/recurring-deposit",
    "credit card": "/personal-banking/cards/credit-card",
}
 
# -------------------------------
# Database Connection
# -------------------------------
conn, cursor = None, None
try:
    conn = mysql.connector.connect(
        host="localhost",
        user="root",       # change if needed
        password="root",   # change if needed
        database="bank_service"
    )
    cursor = conn.cursor(dictionary=True)
    print("✅ Connected to MySQL (bank_service)", file=sys.stderr, flush=True)
except Exception as e:
    print(f"❌ Could not connect to MySQL: {e}", file=sys.stderr, flush=True)
 
# -------------------------------
# Vectorstore (Pinecone + Gemini Embeddings)
# -------------------------------
vectorstore = None
try:
    pc = Pinecone(api_key=PINECONE_API_KEY)
 
    if INDEX_NAME not in pc.list_indexes().names():
        print(f"⚠️ Index '{INDEX_NAME}' not found. Creating...", file=sys.stderr, flush=True)
        pc.create_index(
            name=INDEX_NAME,
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            dimension=768,
            metric="cosine"
        )
        print(f"✅ Index '{INDEX_NAME}' created.", file=sys.stderr, flush=True)
 
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/embedding-001",
        google_api_key=GEMINI_API_KEY
    )
 
    vectorstore = PineconeVectorStore(
        index_name=INDEX_NAME,
        embedding=embeddings,
        pinecone_api_key=PINECONE_API_KEY
    )
 
    print("✅ Connected to Pinecone + Gemini embeddings", file=sys.stderr, flush=True)
 
except Exception as e:
    print("❌ Vectorstore init failed:", str(e), file=sys.stderr, flush=True)
    traceback.print_exc(file=sys.stderr)
 
# -------------------------------
# Browser Tool (view links/content)
# -------------------------------
@mcp.tool()
def browse_icici(query: str) -> str:
    """Browse ICICI website and return cleaned feature-level content or application links."""
    try:
        path = None
        for key, mapped in PATH_MAPPER.items():
            if key in query.lower():
                path = mapped
                break
 
        if not path:
            return f"⚠️ No direct mapping for query '{query}', fetching homepage"
 
        url = BASE_URL + path
        print(f"🌐 Mapped query '{query}' → {url}", file=sys.stderr)
 
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
 
        sections = []
        query_lower = query.lower()
 
        # ✅ If query is about form/application/pdf → search also in /application-forms
        if any(word in query_lower for word in ["form", "application", "pdf", "opening", "apply"]):
            links = [a["href"] for a in soup.find_all("a", href=True)]
            repo_url = BASE_URL + "/personal-banking/application-forms"
            r2 = requests.get(repo_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
            if r2.status_code == 200:
                soup2 = BeautifulSoup(r2.text, "html.parser")
                links.extend([a["href"] for a in soup2.find_all("a", href=True)])
 
            normalized = []
            for link in links:
                if not link.startswith("http"):
                    link = BASE_URL + link
                normalized.append(link)
 
            product = None
            for key in PATH_MAPPER:
                if key in query_lower:
                    product = key
                    break
            if product:
                normalized = [link for link in normalized if product.replace(" ", "").lower() in link.lower()]
 
            if not normalized:
                return f"⚠️ No application form or link found for {query}"
 
            return "✅ Application links found:\n" + "\n".join(normalized)
 
        # ✅ Content scraping rules
        if "document" in query_lower or "documentation" in query_lower:
            for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
                text = tag.get_text(" ", strip=True)
                if any(word in text.lower() for word in [
                    "document", "documents", "required", "documentation",
                    "list of documents", "identity proof", "address proof", "income proof"
                ]):
                    sections.append(text)
 
        elif "withdrawal" in query_lower or "premature" in query_lower:
            for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
                text = tag.get_text(" ", strip=True)
                if any(word in text.lower() for word in [
                    "premature", "withdrawal", "penalty", "rules", "charges", "before maturity"
                ]):
                    sections.append(text)
 
        else:
            for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
                text = tag.get_text(" ", strip=True)
                if any(word in text.lower() for word in [
                    "feature", "benefit", "eligibility", "charge", "document", "documents",
                    "required", "documentation"
                ]):
                    sections.append(text)
 
        if not sections:
            return "No information available"
 
        return "\n".join(sections[:20])
 
    except Exception as e:
        return f"❌ Error browsing ICICI: {e}"
 
# -------------------------------
# Download Form Tool (NEW)
# -------------------------------
@mcp.tool()
def download_form_tool(url: str) -> str:
    """Download an application form (PDF) and save locally in 'downloads/' folder."""
    try:
        filename = url.split("/")[-1]
        if not filename.endswith(".pdf"):
            filename += ".pdf"
        filepath = os.path.join(DOWNLOAD_DIR, filename)
 
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        r.raise_for_status()
        with open(filepath, "wb") as f:
            f.write(r.content)
 
        return f"✅ Form downloaded successfully: {filepath}"
    except Exception as e:
        return f"❌ Error downloading form: {str(e)}"
 
# -------------------------------
# DB Tools
# -------------------------------
@mcp.tool()
def run_sql(query: str) -> str:
    """Run a SQL query dynamically against the bank_service database."""
    if cursor is None:
        return "⚠️ Database connection not available. Please check MySQL."
    try:
        cursor.execute(query)
        if cursor.description:  # SELECT
            rows = cursor.fetchall()
            if not rows:
                return "No results found."
            headers = rows[0].keys()
            output = " | ".join(headers) + "\n"
            output += "\n".join(" | ".join(str(v) for v in r.values()) for r in rows)
            return output
        else:  # INSERT/UPDATE/DELETE
            conn.commit()
            return f"✅ Query executed. Rows affected: {cursor.rowcount}"
    except Exception as e:
        return f"❌ SQL Error: {str(e)}"
 
@mcp.tool()
def get_schema() -> str:
    """Fetch database schema (tables + columns) from bank_service."""
    if cursor is None:
        return "⚠️ Database connection not available. Please check MySQL."
    try:
        cursor.execute("SHOW TABLES;")
        tables = [row[f"Tables_in_{conn.database}"] for row in cursor.fetchall()]
        schema_info = []
        for table in tables:
            cursor.execute(f"DESCRIBE {table};")
            cols = cursor.fetchall()
            schema_info.append(
                f"Table: {table}\n" +
                "\n".join([f"  {col['Field']} {col['Type']}" for col in cols])
            )
        return "\n\n".join(schema_info)
    except Exception as e:
        return f"❌ Error fetching schema: {str(e)}"
 
# -------------------------------
# RAG Tool
# -------------------------------
@mcp.tool()
def search_policy(query: str) -> str:
    """Search bank policy documents for relevant content."""
    if vectorstore is None:
        return "⚠️ Vectorstore not initialized."
    try:
        results = vectorstore.similarity_search(query, k=3)
        if not results:
            return "No policies found."
        return "\n\n".join([doc.page_content for doc in results])
    except Exception as e:
        return f"❌ Error searching policies: {str(e)}"
 
# -------------------------------
# Start MCP
# -------------------------------
if __name__ == "__main__":
    print("✅ Bank MCP Server (DB + RAG + Browser) started... waiting for requests", flush=True)
    mcp.run("stdio")