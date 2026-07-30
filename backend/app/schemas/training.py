from datetime import datetime
from pydantic import BaseModel


class QuizSummary(BaseModel):
    id: str
    title: str
    icon: str
    description: str
    question_count: int


class QuizQuestion(BaseModel):
    q: str
    opts: list[str]
    correct: int
    exp: str


class QuizDetail(BaseModel):
    id: str
    title: str
    icon: str
    description: str
    questions: list[QuizQuestion]


class QuizSubmitRequest(BaseModel):
    score: int
    total: int


class PhishingSimulationSummary(BaseModel):
    id: str
    title: str


class PhishingSimulation(BaseModel):
    id: str
    title: str
    sender_name: str
    sender_email: str
    subject: str
    body: str
    is_phishing: bool
    red_flags: list[str]


class PhishingSubmitRequest(BaseModel):
    answer: bool  # the user's guess: "is this email phishing?"


class PhishingSubmitResponse(BaseModel):
    correct: bool
    is_phishing: bool
    red_flags: list[str]


class TrainingResultOut(BaseModel):
    activity_type: str
    activity_id: str
    score: int
    total: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TrainingStats(BaseModel):
    quizzes_completed: int
    quizzes_available: int
    average_score_percent: float
    phishing_simulations_completed: int
    phishing_simulations_available: int
    recent_results: list[TrainingResultOut]
