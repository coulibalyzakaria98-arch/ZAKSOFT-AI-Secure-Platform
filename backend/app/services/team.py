from sqlalchemy.orm import Session
from app.models.team import TeamMembership


def get_accessible_owner_ids(db: Session, user_id: str) -> list[str]:
    """A user's own id, plus every owner they're a viewer under.

    Used to broaden read-only queries (scans, websites, PDF export) so a
    team member sees the data they were invited to see, without granting
    them the ability to modify it — write endpoints stay scoped to the
    literal resource owner only.
    """
    membership_owner_ids = [
        m.owner_id for m in db.query(TeamMembership).filter(TeamMembership.member_id == user_id).all()
    ]
    return [user_id] + membership_owner_ids
