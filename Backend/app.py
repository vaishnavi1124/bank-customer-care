# app.py
import asyncio
from flask import Flask, request, jsonify
from main_crewai import build_task, crew, with_retry

app = Flask(__name__)

# -------------------------------
# Async runner for CrewAI
# -------------------------------
async def run_chatbot(query: str):
    """Run the CrewAI chatbot asynchronously with retry logic."""
    task = build_task(query)
    crew.tasks = [task]
    result = await with_retry(crew.kickoff_async, {"input": query})
    return str(result)

def run_asyncio(coro):
    """Safe runner for asyncio inside Flask (avoids event loop conflicts)."""
    try:
        return asyncio.run(coro)
    except RuntimeError as e:
        # If there's already an event loop running (e.g. in some servers like uvicorn)
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(coro)

# -------------------------------
# Flask Routes
# -------------------------------
@app.route("/chat", methods=["GET", "POST"])
def chat():
    if request.method == "GET":
        query = request.args.get("query", "").strip()
    else:  # POST
        data = request.get_json(force=True)
        query = (data.get("query", "") if data else "").strip()

    if not query:
        return jsonify({"error": "Missing query"}), 400

    try:
        result = run_asyncio(run_chatbot(query))
        return jsonify({"query": query, "response": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=["GET"])
def home():
    return "✅ Bank Chatbot API is running. Use /chat with GET or POST."

# -------------------------------
# Start server
# -------------------------------
if __name__ == "__main__":
    print("🚀 Flask server running at http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
