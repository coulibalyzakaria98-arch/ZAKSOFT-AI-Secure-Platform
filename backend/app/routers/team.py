from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.config import settings
from app.core.security import get_current_user, hash_password, create_access_token
from app.core.rate_limit import limiter
from app.models.user import User
from app.models.team import TeamInvite, TeamMembership
from app.schemas.team import (
    InviteCreateRequest, InviteOut, InvitePreview,
    InviteAcceptRequest, InviteAcceptResponse, TeamMemberOut,
)
from app.services.email import send_invite_email

router = APIRouter(prefix="/team", tags=["Team"])


def _invite_link(token: str) -> str:
    return f"{settings.FRONTEND_URL}/invite/{token}"


@router.post("/invites", response_model=InviteOut)
@limiter.limit("10/minute")
def create_invite(
    request: Request,
    req: InviteCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    email = req.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Email invalide")

    invite = TeamInvite(owner_id=current_user.id, email=email)
    db.add(invite)
    db.commit()
    db.refresh(invite)

    link = _invite_link(invite.token)
    send_invite_email(email, current_user.full_name or current_user.email, link)

    return InviteOut(
        id=invite.id, email=invite.email, role=invite.role,
        status=invite.status, created_at=invite.created_at, invite_link=link,
    )


@router.get("/invites", response_model=list[InviteOut])
def list_sent_invites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invites = db.query(TeamInvite).filter(TeamInvite.owner_id == current_user.id).order_by(TeamInvite.created_at.desc()).all()
    return [
        InviteOut(
            id=i.id, email=i.email, role=i.role, status=i.status,
            created_at=i.created_at, invite_link=_invite_link(i.token),
        )
        for i in invites
    ]


@router.get("/invites/{token}", response_model=InvitePreview)
def preview_invite(token: str, db: Session = Depends(get_db)):
    invite = db.query(TeamInvite).filter(TeamInvite.token == token).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Invitation introuvable")

    owner = db.query(User).filter(User.id == invite.owner_id).first()
    existing = db.query(User).filter(User.email == invite.email).first()

    return InvitePreview(
        email=invite.email,
        owner_name=owner.full_name or owner.email if owner else "?",
        role=invite.role,
        status=invite.status,
        existing_account=existing is not None,
    )


@router.post("/invites/{token}/accept", response_model=InviteAcceptResponse)
def accept_invite(token: str, req: InviteAcceptRequest, db: Session = Depends(get_db)):
    invite = db.query(TeamInvite).filter(TeamInvite.token == token).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Invitation introuvable")
    if invite.status != "pending":
        raise HTTPException(status_code=400, detail="Cette invitation a déjà été utilisée")

    from datetime import datetime, timezone

    existing = db.query(User).filter(User.email == invite.email).first()

    if existing:
        member = existing
        access_token = None
        requires_login = True
        message = "Compte existant lié à l'équipe — connectez-vous avec votre mot de passe habituel."
    else:
        if not req.password or len(req.password) < 6:
            raise HTTPException(status_code=400, detail="Mot de passe requis (min. 6 caractères) pour créer un compte")
        member = User(
            email=invite.email,
            password_hash=hash_password(req.password),
            full_name=req.full_name,
            role="viewer",
        )
        db.add(member)
        db.flush()
        access_token = create_access_token({"sub": member.id})
        requires_login = False
        message = "Compte créé et lié à l'équipe."

    already_member = db.query(TeamMembership).filter(
        TeamMembership.owner_id == invite.owner_id, TeamMembership.member_id == member.id
    ).first()
    if not already_member:
        db.add(TeamMembership(owner_id=invite.owner_id, member_id=member.id, role=invite.role))

    invite.status = "accepted"
    invite.accepted_at = datetime.now(timezone.utc)
    db.commit()

    return InviteAcceptResponse(message=message, access_token=access_token, requires_login=requires_login)


@router.get("/members", response_model=list[TeamMemberOut])
def list_members(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    memberships = db.query(TeamMembership).filter(TeamMembership.owner_id == current_user.id).all()
    out = []
    for m in memberships:
        user = db.query(User).filter(User.id == m.member_id).first()
        if user:
            out.append(TeamMemberOut(
                membership_id=m.id, user_id=user.id, email=user.email,
                full_name=user.full_name, role=m.role, joined_at=m.created_at,
            ))
    return out


@router.delete("/members/{membership_id}")
def remove_member(
    membership_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = db.query(TeamMembership).filter(
        TeamMembership.id == membership_id, TeamMembership.owner_id == current_user.id
    ).first()
    if not membership:
        raise HTTPException(status_code=404, detail="Membre introuvable")

    db.delete(membership)
    db.commit()
    return {"message": "Membre retiré"}
