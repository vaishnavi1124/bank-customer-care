
# bank_mcp_server.py
import sys, os, traceback, warnings
from typing import Optional

from dotenv import load_dotenv
import mysql.connector

from mcp.server.fastmcp import FastMCP
from langchain_pinecone import PineconeVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from pinecone import Pinecone, ServerlessSpec

# (optional) quiet noisy LC deprecation logs coming from dependencies
try:
    from langchain_core._api.deprecation import LangChainDeprecationWarning
    warnings.filterwarnings("ignore", category=LangChainDeprecationWarning)
except Exception:
    pass

# -------------------------------
# Load env
# -------------------------------
load_dotenv()
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX", "customer-care")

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
# Helpers
# -------------------------------
def _pick_device() -> str:
    """Simple device chooser; adjust if you have CUDA"""
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"

def _model_for_dim(dim: int) -> str:
    """Map Pinecone index dimension -> sentence-transformers model."""
    # Common dims:
    # - 384: all-MiniLM-L6-v2
    # - 768: all-mpnet-base-v2
    if dim == 384:
        return "sentence-transformers/all-MiniLM-L6-v2"
    return "sentence-transformers/all-mpnet-base-v2"  # default 768

def _ensure_index_and_get_dim(pc: Pinecone, name: str) -> int:
    """Ensure index exists; return its dimension."""
    names = pc.list_indexes().names()
    if name in names:
        try:
            desc = pc.describe_index(name)
            dim = int(desc.get("dimension", 768))
            return dim
        except Exception:
            return 768
    # Create new index at 768 if missing
    print(f"⚠️ Index '{name}' not found. Creating at dim=768...", file=sys.stderr, flush=True)
    pc.create_index(
        name=name,
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        dimension=768,
        metric="cosine"
    )
    print(f"✅ Index '{name}' created.", file=sys.stderr, flush=True)
    return 768

# -------------------------------
# Vectorstore (Pinecone + HuggingFace Embeddings)
# -------------------------------
vectorstore: Optional[PineconeVectorStore] = None
try:
    pc = Pinecone(api_key=PINECONE_API_KEY)
    index_dim = _ensure_index_and_get_dim(pc, INDEX_NAME)

    model_name = _model_for_dim(index_dim)
    if model_name.endswith("all-MiniLM-L6-v2") and index_dim != 384:
        print(f"⚠️ Detected index dim={index_dim}, MiniLM=384 -> switching to mpnet.",
              file=sys.stderr, flush=True)
        model_name = "sentence-transformers/all-mpnet-base-v2"
    if model_name.endswith("all-mpnet-base-v2") and index_dim != 768:
        print(f"⚠️ Detected index dim={index_dim}, MPNet=768 -> switching to MiniLM.",
              file=sys.stderr, flush=True)
        model_name = "sentence-transformers/all-MiniLM-L6-v2"

    embeddings = HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": _pick_device()},
        encode_kwargs={"normalize_embeddings": True},
    )

    vectorstore = PineconeVectorStore(
        index_name=INDEX_NAME,
        embedding=embeddings,
        pinecone_api_key=PINECONE_API_KEY,
    )

    print(f"✅ Connected to Pinecone + HuggingFace embeddings ({model_name}, dim={index_dim})",
          file=sys.stderr, flush=True)

except Exception as e:
    print("❌ Vectorstore init failed:", str(e), file=sys.stderr, flush=True)
    traceback.print_exc(file=sys.stderr)

# -------------------------------
# DB Tools
# -------------------------------
@mcp.tool()
def run_sql(query: str) -> str:
    """Run a SQL query dynamically against the bank_service database. Display balance in INR. Use foreign keys to join tables when needed."""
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
# RAG Tools
# -------------------------------
@mcp.tool()
def search_policy(query: str, k: int = 5, with_scores: bool = False) -> str:
    """Search the Pinecone index for relevant policy content."""
    if vectorstore is None:
        return "⚠️ Vectorstore not initialized."
    try:
        if with_scores:
            hits = vectorstore.similarity_search_with_score(query, k=k)  # List[(Document, float)]
            if not hits:
                return "No policies found."
            lines = []
            for doc, score in hits:
                meta = doc.metadata or {}
                src = meta.get("source") or meta.get("file") or meta.get("url") or "unknown"
                lines.append(f"[score={score:.4f}] ({src})\n{doc.page_content}")
            return "\n\n---\n\n".join(lines)
        else:
            docs = vectorstore.similarity_search(query, k=k)  # List[Document]
            if not docs:
                return "No policies found."
            lines = []
            for doc in docs:
                meta = doc.metadata or {}
                src = meta.get("source") or meta.get("file") or meta.get("url") or "unknown"
                lines.append(f"({src})\n{doc.page_content}")
            return "\n\n---\n\n".join(lines)
    except Exception as e:
        return f"❌ Error searching policies: {str(e)}"

@mcp.tool()
def search_policy_json(query: str, k: int = 5) -> dict:
    """Return JSON list of {content, score, source, metadata}."""
    if vectorstore is None:
        return {"error": "Vectorstore not initialized."}
    try:
        hits = vectorstore.similarity_search_with_score(query, k=k)
        return {
            "query": query,
            "results": [
                {
                    "content": doc.page_content,
                    "score": float(score),
                    "source": (doc.metadata or {}).get("source")
                              or (doc.metadata or {}).get("file")
                              or (doc.metadata or {}).get("url"),
                    "metadata": doc.metadata or {},
                }
                for doc, score in (hits or [])
            ],
        }
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def register_complaint(customer_id: str, complaint_description: str, account_number: str) -> str:
    """
    Manages customer complaints. Validates account ownership before registering.
    If the description is about a new issue, it registers it.
    If the description indicates closing a complaint, it closes the most recent open one.
    Does not create a duplicate record if an identical open complaint already exists.
    """
    if cursor is None or conn is None:
        return "⚠️ Database connection not available. Please check MySQL."

    try:
        # --- Close Complaint Logic (no changes needed here) ---
        if "close" in complaint_description.lower() or "closure" in complaint_description.lower():
            find_sql = """
                SELECT complaint_id FROM complaint_registration
                WHERE customer_id = %s AND status = 'Open'
                ORDER BY registered_on DESC LIMIT 1
            """
            cursor.execute(find_sql, (int(customer_id),))
            result = cursor.fetchone()

            if result:
                complaint_to_close_id = result['complaint_id']
                update_sql = "UPDATE complaint_registration SET status = 'Closed' WHERE complaint_id = %s"
                cursor.execute(update_sql, (complaint_to_close_id,))
                conn.commit()
                return f"✅ Complaint with ID {complaint_to_close_id} has been successfully closed."
            else:
                return f"⚠️ No open complaints were found for customer ID {customer_id}."

        # --- Register New Complaint Logic ---
        else:
            # ✅ === START: NEW ACCOUNT OWNERSHIP VALIDATION === ✅
            try:
                # 1. Query the 'account' table to find the owner of the given account_number.
                validation_sql = "SELECT customer_id FROM account WHERE account_number = %s"
                cursor.execute(validation_sql, (account_number,))
                account_owner = cursor.fetchone()

                # 2. Check if the account number even exists.
                if not account_owner:
                    return f"❌ Error: The account number '{account_number}' does not exist."

                # 3. Compare the authenticated customer_id with the actual owner from the database.
                if account_owner['customer_id'] != int(customer_id):
                    # This is the crucial security check.
                    return f"❌ Security Alert: You do not have permission to access account '{account_number}'."

            except ValueError:
                return "❌ Error: The customer_id must be a valid number for validation."
            except Exception as e:
                return f"❌ An unexpected error occurred during account validation: {str(e)}"
            # ✅ === END: NEW ACCOUNT OWNERSHIP VALIDATION === ✅

            # If validation passes, proceed with the duplicate check.
            check_sql = """
                SELECT complaint_id FROM complaint_registration
                WHERE customer_id = %s AND account_number = %s AND complaint_description = %s AND status = 'Open'
            """
            cursor.execute(check_sql, (int(customer_id), account_number, complaint_description))
            existing_complaint = cursor.fetchone()

            if existing_complaint:
                return f"⚠️ An open complaint with the same details already exists (ID: {existing_complaint['complaint_id']})."
            
            # If no duplicate, proceed with insertion.
            sql = "INSERT INTO complaint_registration (customer_id, complaint_description, account_number) VALUES (%s, %s, %s)"
            cursor.execute(sql, (int(customer_id), complaint_description, account_number))
            conn.commit()
            complaint_id = cursor.lastrowid
            return f"✅ Complaint registered successfully. Your complaint ID is {complaint_id}."

    except mysql.connector.Error as err:
        if err.errno == 1452: # Foreign key constraint fails
            return f"❌ Error: Customer with ID '{customer_id}' was not found."
        return f"❌ SQL Error: {str(err)}"
    except ValueError:
        return "❌ Error: The customer_id must be a valid number."
    except Exception as e:
        return f"❌ An unexpected error occurred: {str(e)}"
# -------------------------------
# Helper exported for main_crewai.py
# -------------------------------
def get_customer_name(customer_id: str) -> Optional[str]:
    """Fetch full_name of a customer from DB by customer_id."""
    if cursor is None:
        return None
    try:
        cursor.execute(
            "SELECT full_name FROM customer_master WHERE customer_id = %s",
            (customer_id,),
        )
        row = cursor.fetchone()
        if row and "full_name" in row:
            return row["full_name"]
        return None
    except Exception as e:
        print(f"❌ Error fetching customer name: {e}", file=sys.stderr, flush=True)
        return None

# Explicit export list to make imports obvious
__all__ = [
    "run_sql",
    "get_schema",
    "search_policy",
    "search_policy_json",
    "get_customer_name",
    "register_complaint",
    
]

# -------------------------------
# Start MCP
# -------------------------------
if __name__ == "__main__":
    print("✅ Bank MCP Server (DB + RAG) started... waiting for requests", flush=True)
    mcp.run("stdio")
