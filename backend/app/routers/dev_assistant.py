from fastapi import APIRouter, HTTPException, Request

from app.core.rate_limit import limiter
from app.schemas.dev_assistant import CodeAnalysisRequest, CodeAnalysisResponse
from app.services.code_scanner import analyze_code, SUPPORTED_LANGUAGES
from app.services.ai_report import generate_code_review

router = APIRouter(prefix="/dev", tags=["Dev Assistant"])

MAX_CODE_LENGTH = 20_000


@router.post("/analyze", response_model=CodeAnalysisResponse)
@limiter.limit("10/minute")
def analyze(request: Request, req: CodeAnalysisRequest):
    """Analyze pasted source code for common vulnerability patterns + AI review.
    No auth required — nothing is persisted, matching /api/scan and /api/chat.
    """
    code = req.code.strip()
    if not code:
        raise HTTPException(status_code=400, detail="Code vide")
    if len(code) > MAX_CODE_LENGTH:
        raise HTTPException(status_code=400, detail=f"Code trop long (max {MAX_CODE_LENGTH} caractères)")

    language = req.language.lower()
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Langage non supporté. Choisissez parmi : {', '.join(sorted(SUPPORTED_LANGUAGES))}",
        )

    findings = analyze_code(code, language)
    critical = sum(1 for f in findings if f["level"] == "critical")
    warning = sum(1 for f in findings if f["level"] == "warning")
    score = max(0, 100 - 20 * critical - 8 * warning)

    ai_review = generate_code_review(language, findings)

    return CodeAnalysisResponse(language=language, findings=findings, score=score, ai_review=ai_review)
