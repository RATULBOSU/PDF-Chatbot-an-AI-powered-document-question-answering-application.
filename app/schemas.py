from pydantic import BaseModel, Field

class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)

class Source(BaseModel):
    section: str
    page: int
    type: str
    label: str = ""

class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
