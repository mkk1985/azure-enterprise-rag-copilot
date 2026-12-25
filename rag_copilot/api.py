"""LOCAL synthetic demonstration only. No user authentication or cloud model access."""
from fastapi import FastAPI
from pydantic import BaseModel, Field, ConfigDict
from .core import Copilot, LocalRetriever, ExtractiveAnswerer

app = FastAPI(title="Synthetic knowledge copilot - local demo", version="0.1.0")
copilot = Copilot(LocalRetriever(), ExtractiveAnswerer())

class Request(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1, max_length=500)

@app.get("/health")
def health():
    return {"status": "ok", "mode": "synthetic-public-only"}

@app.post("/ask")
def ask(request: Request):
    # HTTP never accepts caller-supplied roles; only public synthetic data.
    return copilot.ask(request.question, ("public",)).to_dict()
