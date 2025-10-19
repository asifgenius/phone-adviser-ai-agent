from pydantic import BaseModel, Field

class QueryRequest(BaseModel):
    question: str = Field(..., description="Natural language question about Samsung phones")

class QueryResponse(BaseModel):
    answer: str = Field(..., description="Generated answer combining specs and recommendations")