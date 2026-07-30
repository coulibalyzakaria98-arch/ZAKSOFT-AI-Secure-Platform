from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.training import TrainingResult
from app.services import training_content as content
from app.schemas.training import (
    QuizSummary, QuizDetail, QuizSubmitRequest,
    PhishingSimulationSummary, PhishingSimulation, PhishingSubmitRequest, PhishingSubmitResponse,
    TrainingStats, TrainingResultOut,
)

router = APIRouter(prefix="/training", tags=["Training"])


@router.get("/quizzes", response_model=list[QuizSummary])
def list_quizzes():
    return content.get_quiz_summaries()


@router.get("/quizzes/{quiz_id}", response_model=QuizDetail)
def get_quiz(quiz_id: str):
    quiz = content.get_quiz(quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz introuvable")
    return quiz


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(
    quiz_id: str,
    req: QuizSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quiz = content.get_quiz(quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz introuvable")

    result = TrainingResult(
        user_id=current_user.id,
        activity_type="quiz",
        activity_id=quiz_id,
        score=req.score,
        total=req.total,
    )
    db.add(result)
    db.commit()
    return {"message": "Résultat enregistré", "score": req.score, "total": req.total}


@router.get("/phishing-simulations", response_model=list[PhishingSimulationSummary])
def list_phishing_simulations():
    return content.get_phishing_simulation_summaries()


@router.get("/phishing-simulations/{sim_id}", response_model=PhishingSimulation)
def get_phishing_simulation(sim_id: str):
    sim = content.get_phishing_simulation(sim_id)
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation introuvable")
    return sim


@router.post("/phishing-simulations/{sim_id}/submit", response_model=PhishingSubmitResponse)
def submit_phishing_simulation(
    sim_id: str,
    req: PhishingSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sim = content.get_phishing_simulation(sim_id)
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation introuvable")

    correct = req.answer == sim["is_phishing"]
    result = TrainingResult(
        user_id=current_user.id,
        activity_type="phishing",
        activity_id=sim_id,
        score=1 if correct else 0,
        total=1,
    )
    db.add(result)
    db.commit()

    return PhishingSubmitResponse(correct=correct, is_phishing=sim["is_phishing"], red_flags=sim["red_flags"])


@router.get("/stats", response_model=TrainingStats)
def get_training_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = (
        db.query(TrainingResult)
        .filter(TrainingResult.user_id == current_user.id)
        .order_by(TrainingResult.created_at.desc())
        .all()
    )

    quiz_results = [r for r in results if r.activity_type == "quiz"]
    phishing_results = [r for r in results if r.activity_type == "phishing"]

    quizzes_completed = len({r.activity_id for r in quiz_results})
    phishing_completed = len({r.activity_id for r in phishing_results})

    if quiz_results:
        avg = sum(r.score / r.total for r in quiz_results if r.total) / len(quiz_results) * 100
    else:
        avg = 0.0

    return TrainingStats(
        quizzes_completed=quizzes_completed,
        quizzes_available=len(content.QUIZZES),
        average_score_percent=round(avg, 1),
        phishing_simulations_completed=phishing_completed,
        phishing_simulations_available=len(content.PHISHING_SIMULATIONS),
        recent_results=[TrainingResultOut.model_validate(r) for r in results[:10]],
    )
