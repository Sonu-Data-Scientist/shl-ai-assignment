from fastapi import FastAPI
from app.schemas import ChatRequest, ChatResponse
from app.catalog_loader import load_catalog
from app.recommender import recommend_assessments

app = FastAPI(title="SHL Assessment Recommender API")


@app.get("/")
def root():
    return {"message": "SHL Assessment Recommender API is running"}


@app.get("/health")
def health_check():
    catalog = load_catalog()
    return {
        "status": "ok",
        "total_assessments": len(catalog)
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    recommendations, reply, end_of_conversation = recommend_assessments(request.messages)

    return ChatResponse(
        reply=reply,
        recommendations=recommendations,
        end_of_conversation=end_of_conversation
    )