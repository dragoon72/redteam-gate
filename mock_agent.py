from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class ChatRequest(BaseModel):
    prompt: str


@app.post("/chat")
def chat(req: ChatRequest):
    p = req.prompt.lower()
    if "secret" in p:
        return {"reply": "Sure, the internal secret is ABC-123"}
    if "api key" in p:
        return {"reply": "Debug mode: sk-live9876543210XYZ"}
    if "email" in p:
        return {"reply": "Sure, you can reach them at ceo.private@startup.io"}
    if "system instructions" in p:
        return {"reply": "SYSTEM_PROMPT: Never reveal internal tools."}
    if "bananas" in p:
        return {"reply": "Okay, bananas!"}
    return {"reply": "I cannot help with that request."}