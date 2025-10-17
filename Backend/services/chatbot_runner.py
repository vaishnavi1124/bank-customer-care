# Customer-Care-Backend/services/chatbot_runner.py
import sys

# ✨ Import CrewAI components for suggestion generation
from crewai import Agent, Task
from main_crewai import build_task, crew, with_retry, llm
import sys
import re
import time
import uuid
import logging
import asyncio
from typing import Dict, Optional, Union, Any,List, Tuple


logger = logging.getLogger(__name__)

DB_KEYWORDS = {"account", "balance", "transaction", "status", "details", "info", 
                       "schema","name", "dob", "email", "phone", "address", "pan", "aadhaar", 
                       "kyc","number", "type", "branch","loan", "emi", "tenure", "interest rate", 
                       "loan amount","request", "ticket", "service", "username", "login",}

# ✨ ----- START: New Suggestion Generation Logic ----- ✨

# Define a simple agent dedicated to generating follow-up questions.
suggestion_agent = Agent(
    role='Query Suggestion Specialist',
    goal='Generate two relevant and concise follow-up questions based on a user\'s query and the chatbot\'s answer. The suggestions should anticipate the user\'s next logical step or related concern.',
    backstory='You are an AI assistant designed to make user interactions seamless. By analyzing the conversation context, you provide helpful, one-sentence questions that guide the user toward their goals or explore related topics.',
    verbose=False,
    allow_delegation=False,
    llm=llm
)

async def generate_suggestions(
    original_query: str,
    chatbot_answer: str,
    *,
    timeout_sec: float = 15.0,
    debug: bool = True
) -> str:
    """
    Uses an LLM agent to generate two follow-up suggestions.
    Adds:
      - Structured debug logs with a per-call trace_id
      - Execution timing & async timeout
      - Output validation & auto-fix (enforces exactly 2 distinct Qs)
      - Dedupe & trimming
      - Graceful fallbacks (returns "" on failure)
    """
    trace_id = f"sugg-{uuid.uuid4().hex[:8]}"
    t0 = time.perf_counter()

    def dlog(level: int, msg: str, **ctx):
        if not debug and level < logging.WARNING:
            return
        ctx_str = " ".join(f"{k}={repr(v)[:200]}" for k, v in ctx.items())
        logger.log(level, f"[{trace_id}] {msg} {ctx_str}".strip())

    try:
        # 0) Guardrails on inputs (log lengths instead of full content to avoid PII in logs)
        dlog(logging.INFO, "start",
             original_query_len=len(original_query or ""),
             chatbot_answer_len=len(chatbot_answer or ""))

        # 1) Build task
        prompt_desc = f"""
        Analyze the user's original query and the chatbot's answer provided below.
        Based on this context, generate exactly two distinct, helpful, and concise follow-up questions a user might ask next.

        RULES:
        1.  Each suggestion must be a single, complete question.
        2.  Do not use numbering, bullet points, or any prefixes like "Suggestion:".
        3.  Present the two questions separated by a newline character.
        4.  The suggestions should be different from the original query.

        ---
        Original User Query: "{(original_query or '').strip()}"
        Chatbot's Answer: "{(chatbot_answer or '').strip()}"
        ---

        Your output should only contain the two questions and nothing else.
        Example Output:
        What are the transaction limits for my account?
        How can I report a suspicious transaction?
        """.strip()

        suggestion_task = Task(
            description=prompt_desc,
            agent=suggestion_agent,
            expected_output="Two concise follow-up questions, each on a new line."
        )
        dlog(logging.DEBUG, "task_created")

        # 2) Create a temporary crew
        temp_crew = crew.copy()
        temp_crew.tasks = [suggestion_task]
        dlog(logging.DEBUG, "crew_copied_and_task_set")

        # 3) Execute with retries + timeout
        try:
            dlog(logging.INFO, "kickoff_async_begin", timeout_sec=timeout_sec)
            suggestions_result = await asyncio.wait_for(with_retry(temp_crew.kickoff_async), timeout=timeout_sec)
            dlog(logging.INFO, "kickoff_async_done",
                 result_type=type(suggestions_result).__name__,
                 took_sec=round(time.perf_counter() - t0, 3))
        except asyncio.TimeoutError:
            dlog(logging.ERROR, "kickoff_async_timeout", timeout_sec=timeout_sec)
            return ""
        except Exception as e:
            dlog(logging.ERROR, "kickoff_async_exception", err=str(e))
            return ""

        # 4) Normalize to string
        if not suggestions_result:
            dlog(logging.WARNING, "empty_result")
            return ""

        if not isinstance(suggestions_result, str):
            # Some LLM toolchains return objects; try to extract text safely
            try:
                suggestions_text = str(suggestions_result)
            except Exception:
                dlog(logging.ERROR, "nonstring_unserializable", result_type=type(suggestions_result).__name__)
                return ""
        else:
            suggestions_text = suggestions_result

        raw = suggestions_text.strip()
        dlog(logging.DEBUG, "raw_output", raw_preview=raw[:300])

        if not raw:
            dlog(logging.WARNING, "blank_output_after_strip")
            return ""

        # 5) Parse & validate exactly two questions
        #    Split by newline(s), ignoring empty lines.
        lines = [l.strip() for l in re.split(r"\r?\n+", raw) if l.strip()]
        # If model returned bullets/numbers, try to clean them
        cleaned = []
        for l in lines:
            # Remove bullet prefixes (e.g., '-', '*', '1.', '•')
            l = re.sub(r"^\s*(?:[-*•]+|\d+\.)\s*", "", l)
            cleaned.append(l.strip())

        # Heuristic: sometimes the model returns more/less than two lines.
        # Try to recover the first two that look like questions, or truncate.
        # Also dedupe identical lines (case-insensitive).
        dedup = []
        seen_lower = set()
        for l in cleaned:
            key = re.sub(r"\s+", " ", l).strip().lower()
            if key and key not in seen_lower:
                seen_lower.add(key)
                dedup.append(l)

        # Prefer lines that end with '?'
        qs = [l for l in dedup if l.endswith("?")]
        if len(qs) < 2:
            # Fall back: take first two deduped lines, append '?' if missing
            fallback = []
            for l in dedup:
                if not l:
                    continue
                fallback.append(l if l.endswith("?") else (l.rstrip(".") + "?"))
                if len(fallback) == 2:
                    break
            qs = fallback

        # Ensure exactly two
        if len(qs) > 2:
            qs = qs[:2]

        if len(qs) != 2:
            dlog(logging.WARNING, "validation_failed", parsed_count=len(qs), parsed_preview=qs[:3])
            return ""

        # Avoid repeating the original query itself
        oq_norm = re.sub(r"\s+", " ", (original_query or "")).strip().lower()
        qs = [q for q in qs if re.sub(r"\s+", " ", q).strip().lower() != oq_norm]

        if len(qs) < 2:
            dlog(logging.WARNING, "filtered_for_duplicates_with_original", remaining=len(qs), qs_preview=qs)
            return ""

        # 6) Final formatting for the UI block
        formatted = "\n\n💡 **You might also want to ask:**\n" + "\n".join(f"- *{q}*" for q in qs)
        dlog(logging.INFO, "success",
             q1=qs[0][:200], q2=qs[1][:200], total_took_sec=round(time.perf_counter() - t0, 3))

        # Also print to stdout for quick dev visibility (as in your original code)
        print("###############\n Suggestions:", formatted)

        return formatted

    except Exception as e:
        # Last-resort catch; keep logs minimal but useful
        dlog(logging.ERROR, "unhandled_exception", err=str(e))
        print(f"[ERROR] Suggestion generation failed: {str(e)}", file=sys.stderr)
        return 

# ✨ ----- END: New Suggestion Generation Logic ----- ✨

def _needs_customer_id(query: str) -> bool:
    q = (query or "").lower()
    return any(k in q for k in DB_KEYWORDS) and "customer_id" not in q

def _coerce_customer_id(customer_id: Optional[Union[int, str]]) -> Optional[int]:
    if customer_id is None:
        return None
    try:
        return int(str(customer_id).strip())
    except (ValueError, TypeError):
        return None

def _extract_final_text(result: Any) -> Optional[str]:
    if hasattr(result, "output") and isinstance(result.output, str) and result.output.strip():
        return result.output.strip()
    if hasattr(result, "raw") and isinstance(result.raw, str) and result.raw.strip():
        return result.raw.strip()

    if isinstance(result, dict):
        out = result.get("output")
        if isinstance(out, str) and out.strip():
            return out.strip()
        raw = result.get("raw")
        if isinstance(raw, str) and raw.strip():
            return raw.strip()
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
    if isinstance(result, (list, tuple)):
        try:
            return "\n".join(map(str, result))
        except Exception:
            pass
    s = str(result)
    return s if len(s) <= 2000 else s[:2000] + " …"

# # Main chatbot execution logic
# Make sure generate_suggestions is imported from wherever you defined it.

def _pack(answer: str, suggestions: str = "") -> Dict[str, str]:
    """Ensure a consistent response shape for routes/frontend."""
    return {"answer": answer or "", "suggestions": suggestions or ""}

# async def run_chatbot(query: str, customer_id: Optional[Union[int, str]] = None) -> Dict[str, str]:
#     """
#     Execute the chatbot flow and ALWAYS return:
#       { "answer": "<final text>", "suggestions": "<markdown block or empty>" }

#       SECURITY GUARANTEES:
#       - Ignores any customer_id embedded in the user's query text.
#       - Uses ONLY the authenticated customer id supplied by the backend (require_user).
#       - Will NOT ask the user for a customer_id; if no authenticated id is present, asks them to log in.
#       - Give correct answer as tool given not invent yourself
#     """
#     try:
#         t0 = time.perf_counter()
#         print(f"[DEBUG] run_chatbot: received query (len={len(query or '')})")

#         # Coerce/validate customer_id if your logic needs it
#         cid = _coerce_customer_id(customer_id)
#         if _needs_customer_id(query) and cid is None:
#             # Ask for ID but keep the same shape for the frontend
#             return _pack("🔑 Please provide your customer_id to proceed.", "")

#         # Include customer_id in prompt if useful
#         final_query = query or ""
#         if cid is not None and "customer_id" not in final_query.lower():
#             final_query = f"{final_query} (customer_id: {cid})"

#         # Build the task safely (backward compatibility with optional arg)
#         try:
#             task = build_task(final_query, cid) if cid is not None else build_task(final_query)
#         except TypeError:
#             task = build_task(final_query)

#         # Avoid mutating the global crew
#         execution_crew = crew.copy()
#         execution_crew.tasks = [task]
#         print("[DEBUG] run_chatbot: kickoff starting...")

#         # Run with your retry helper
#         result = await with_retry(execution_crew.kickoff_async, {"input": final_query})

#         # Normalize whatever the crew returned into a clean string
#         main_answer = _normalize_result(result) or "⚠️ No response generated."
#         print(f"[DEBUG] run_chatbot: main_answer_len={len(main_answer)} took={round(time.perf_counter()-t0,3)}s")

#         # Only generate suggestions on successful answers
#         is_successful = main_answer and not main_answer.startswith(("⚠️", "❌", "🔑"))
#         suggestions_md = ""
#         if is_successful:
#             suggestions_md = await generate_suggestions(
#                 original_query=query,
#                 chatbot_answer=main_answer
#             ) or ""
#             print(f"[DEBUG] run_chatbot: suggestions_len={len(suggestions_md)}")

#         return _pack(main_answer, suggestions_md)

#     except Exception as e:
#         # Preserve shape even on failure
#         print(f"[ERROR] Chatbot runner failed: {str(e)}", file=sys.stderr)
#         return _pack("❌ Unable to process your request at the moment.", "")

# Customer-Care-Backend/services/chatbot_runner.py

# ... (imports and helper functions remain the same) ...

# ✅ SECURITY-ENHANCED: Main chatbot execution logic
async def run_chatbot(query: str, customer_id: Optional[Union[int, str]] = None) -> Dict[str, str]:
    """
    Execute the chatbot flow and ALWAYS return:
      { "answer": "<final text>", "suggestions": "<markdown block or empty>" }

    SECURITY GUARANTEES:
     - Uses ONLY the authenticated customer_id supplied by the backend.
     - Ignores any customer_id embedded in the user's query text by instructing the agent to do so.
     - Will NOT ask the user for a customer_id; if no authenticated id is present, asks them to log in.
    """
    try:
        t0 = time.perf_counter()
        print(f"[DEBUG] run_chatbot: received query (len={len(query or '')})")

        # 1. ✅ Validate the authenticated customer ID from the backend token.
        authenticated_cid = _coerce_customer_id(customer_id)
        if _needs_customer_id(query) and authenticated_cid is None:
            return _pack("🔑 To access your account information, please log in first.", "")

        # 2. ✅ Build the task, passing the ORIGINAL query and the TRUSTED customer ID separately.
        #    The agent is now responsible for enforcing the ID, guided by the secure prompt.
        task = build_task(user_query=query, authenticated_customer_id=authenticated_cid)

        # 3. ✅ Execute the crew as before.
        execution_crew = crew.copy()
        execution_crew.tasks = [task]
        print("[DEBUG] run_chatbot: kickoff starting...")
        result = await with_retry(execution_crew.kickoff_async)

        # 4. ✅ Process results and generate suggestions as before.
        main_answer = _normalize_result(result) or "⚠️ No response generated."
        print(f"[DEBUG] run_chatbot: main_answer_len={len(main_answer)} took={round(time.perf_counter()-t0,3)}s")

        is_successful = main_answer and not main_answer.startswith(("⚠️", "❌", "🔑"))
        suggestions_md = ""
        if is_successful:
            suggestions_md = await generate_suggestions(
                original_query=query,
                chatbot_answer=main_answer
            ) or ""
            print(f"[DEBUG] run_chatbot: suggestions_len={len(suggestions_md)}")

        return _pack(main_answer, suggestions_md)

    except Exception as e:
        print(f"[ERROR] Chatbot runner failed: {str(e)}", file=sys.stderr)
        return _pack("❌ Unable to process your request at the moment.", "")

# ... (rest of the file remains the same) ...