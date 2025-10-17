# # Customer-Care-Backend/routes/chat.py
# from fastapi import APIRouter, HTTPException, Query, Depends
# from models.schema import ChatRequest
# from services.chatbot_runner import run_chatbot
# from utils.security import require_user

# router = APIRouter()

# @router.get("/chat")
# async def chat_get(
#     query: str = Query(..., min_length=1),
#     user=Depends(require_user)
# ):
#     try:
#         customer_id = user["customer_id"]
#         result = await run_chatbot(query.strip(), customer_id)
#         print(f"[DEBUG] chatbot Get:\n\n Customer_id: {customer_id}\nquery: {query}, \nresponse: {result}")
#         return {"query": query, "response": result, "customer_id": customer_id}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# @router.post("/chat")
# async def chat_post(
#     req: ChatRequest,
#     user=Depends(require_user)
# ):
#     try:
#         customer_id = user["customer_id"]
#         result = await run_chatbot(req.query.strip(), customer_id)
#         print(f"[DEBUG] chatbot Post:\n\ncustomer_id: {customer_id} \nquery: {req.query}, \nresponse: {result} ")
#         return {"query": req.query, "response": result, "customer_id": customer_id}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# Customer-Care-Backend/routes/chat.py
from fastapi import APIRouter, HTTPException, Query, Depends
from models.schema import ChatRequest
from services.chatbot_runner import run_chatbot
from utils.security import require_user

router = APIRouter()

@router.get("/chat")
async def chat_get(
    query: str = Query(..., min_length=1),
    user=Depends(require_user)
):
    try:
        customer_id = user["customer_id"]
        result = await run_chatbot(query.strip(), customer_id)

        # unpack
        answer = result.get("answer", "")
        suggestions = result.get("suggestions", "")

        print(
            f"[DEBUG] chatbot GET\n"
            f"# Customer-Care-Backend/routes/chat.py"
            f" customer_id: {customer_id}\n"
            f" query: {query}\n"
            f" answer: {answer}\n"
            f" suggestions: {suggestions}"
        )

        return {
            "query": query,
            "customer_id": customer_id,
            "answer": answer,
            "suggestions": suggestions,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat")
async def chat_post(
    req: ChatRequest,
    user=Depends(require_user)
):
    try:
        customer_id = user["customer_id"]
        result = await run_chatbot(req.query.strip(), customer_id)

        # unpack
        answer = result.get("answer", "")
        suggestions = result.get("suggestions", "")

        print(
            f"[DEBUG] chatbot POST\n"
            f" customer_id: {customer_id}\n"
            f" query: {req.query}\n"
            f" answer: {answer}\n"
            f" suggestions: {suggestions}"
        )

        return {
            "query": req.query,
            "customer_id": customer_id,
            "answer": answer,
            "suggestions": suggestions,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
