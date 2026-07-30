import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint
from app.database.connection import Base


class TeamInvite(Base):
    __tablename__ = "team_invites"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    email = Column(String, nullable=False)
    token = Column(String, unique=True, nullable=False, default=lambda: uuid.uuid4().hex)
    role = Column(String, default="viewer")
    status = Column(String, default="pending")  # pending | accepted | revoked
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    accepted_at = Column(DateTime, nullable=True)


class TeamMembership(Base):
    """A viewer's access to an owner's websites/scans — the relationship
    the flat User.role column alone can't express."""
    __tablename__ = "team_memberships"
    __table_args__ = (UniqueConstraint("owner_id", "member_id", name="uq_team_membership_owner_member"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    member_id = Column(String, ForeignKey("users.id"), nullable=False)
    role = Column(String, default="viewer")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
