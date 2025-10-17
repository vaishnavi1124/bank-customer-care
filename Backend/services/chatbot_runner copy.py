# Customer-Care-Backend/services/chatbot_runner.py

# from main_crewai import build_task, crew, with_retry

# async def run_chatbot(query: str, customer_id: int):
#     try:
#         print(f"[DEBUG] Received query: {query} for customer_id: {customer_id}")
#         task = build_task(query, customer_id)
#         crew.tasks = [task]
#         print("[DEBUG] Starting Crew kickoff...")
#         result = await with_retry(crew.kickoff_async, {"input": query})
#         print("[DEBUG] Crew result:", result)
#         return str(result)
#     except Exception as e:
#         print("[ERROR] Chatbot runner failed:", str(e))
#         raise


import sys
from typing import Optional, Any
from main_crewai import build_task, crew, with_retry

DB_KEYWORDS = {
    "account", "balance", "transaction", "status", "details", "info",
    "schema","name", "dob", "email", "phone", "address", "pan", "aadhaar",
    "kyc","number", "type", "branch","loan", "emi", "tenure", "interest rate",
    "loan amount","request", "ticket", "service", "username", "login",
    "complaint", "issue", "register complaint"
}

def _needs_customer_id(query: str) -> bool:
    q = (query or "").lower()
    return any(k in q for k in DB_KEYWORDS) and "customer_id" not in q

def _coerce_customer_id(customer_id: Optional[int | str]) -> Optional[int]:
    if customer_id is None:
        return None
    try:
        return int(str(customer_id).strip())
    except (ValueError, TypeError):
        return None

def _extract_final_text(result: Any) -> Optional[str]:
    """
    Return only the final user-facing text if present.
    Priority:
      1) result.output (CrewOutput-style)
      2) result.raw
      3) dict["output"]
      4) dict["raw"]
      5) last tasks_output item’s 'raw'
    """
    # 1) CrewOutput-like
    if hasattr(result, "output") and isinstance(result.output, str) and result.output.strip():
        return result.output.strip()

    # 2) Some frameworks expose .raw
    if hasattr(result, "raw") and isinstance(result.raw, str) and result.raw.strip():
        return result.raw.strip()

    # If it's a dict-like
    if isinstance(result, dict):
        # 3) dict["output"]
        out = result.get("output")
        if isinstance(out, str) and out.strip():
            return out.strip()

        # 4) dict["raw"]
        raw = result.get("raw")
        if isinstance(raw, str) and raw.strip():
            return raw.strip()

        # 5) last tasks_output 'raw'
        to = result.get("tasks_output")
        if isinstance(to, list) and to:
            last = to[-1]
            if isinstance(last, dict):
                last_raw = last.get("raw")
                if isinstance(last_raw, str) and last_raw.strip():
                    return last_raw.strip()

    return None

def _normalize_result(result: Any) -> str:
    text = _extract_final_text(result)
    if text:
        return text
    # Fallbacks
    if isinstance(result, (list, tuple)):
        try:
            return "\n".join(map(str, result))
        except Exception:
            pass
    # Last resort: short str()
    s = str(result)
    # Trim extremely verbose outputs just in case
    return s if len(s) <= 2000 else s[:2000] + " …"

# Chatbot execution logic with optional customer_id
async def run_chatbot(query: str, customer_id: int | str | None = None) -> str:
    try:
        # Minimal debug; remove noisy repr() dumps
        print(f"[DEBUG] Received query: {query}")

        # If the query likely needs a customer_id and none was provided, short-circuit
        cid = _coerce_customer_id(customer_id)
        if _needs_customer_id(query) and cid is None:
            return "🔑 Please provide your customer_id to proceed."

        final_query = query
        if cid is not None and "customer_id" not in (query or "").lower():
            final_query = f"{query} (customer_id: {cid})"

        # Build task (support both signatures)
        try:
            task = build_task(final_query, cid) if cid is not None else build_task(final_query)
        except TypeError:
            task = build_task(final_query)

        crew.tasks = [task]
        print("[DEBUG] Starting Crew kickoff...")

        result = await with_retry(crew.kickoff_async, {"input": final_query})

        # Only the final text back
        return _normalize_result(result) or "⚠️ No response generated."

    except Exception as e:
        print("[ERROR] Chatbot runner failed:", str(e), file=sys.stderr)
        return "❌ Unable to process your request at the moment."
