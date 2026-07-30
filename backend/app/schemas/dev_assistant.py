from pydantic import BaseModel


class CodeAnalysisRequest(BaseModel):
    code: str
    language: str  # python | javascript | php


class CodeFinding(BaseModel):
    level: str
    title: str
    desc: str
    line: int


class AIReviewOut(BaseModel):
    summary: str
    dangers: str
    action_plan: str
    full_text: str


class CodeAnalysisResponse(BaseModel):
    language: str
    findings: list[CodeFinding]
    score: int
    ai_review: AIReviewOut
