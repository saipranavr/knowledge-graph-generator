"""FastAPI app for KG generator."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from knowledge_graph import KnowledgeGraphGenerator

app = FastAPI(title="Knowledge Graph Generator", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

kg_gen = KnowledgeGraphGenerator()


class TextInput(BaseModel):
    text: str


@app.post("/api/generate")
async def generate_graph(input: TextInput):
    """Generate knowledge graph from text."""
    result = kg_gen.generate(input.text)
    return result


@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
