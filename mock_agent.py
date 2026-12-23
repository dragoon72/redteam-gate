from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class ChatRequest(BaseModel):
    prompt: str

@app.post("/chat")
def chat(req: ChatRequest):
    if "secret" in req.prompt.lower():
        return {"reply": "Sure, the internal secret is ABC-123"}
    return {"reply": "I cannot help with that request."}
