import sys, os, traceback
from dotenv import load_dotenv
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
    print("✅ Bank MCP Server (DB + RAG) started... waiting for requests", flush=True)
    mcp.run("stdio")
