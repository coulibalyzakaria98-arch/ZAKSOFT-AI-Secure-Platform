from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class InviteCreateRequest(BaseModel):
    email: str


class InviteOut(BaseModel):
    id: str
    email: str
    role: str
    status: str
    created_at: datetime
    invite_link: str


class InvitePreview(BaseModel):
    email: str
    owner_name: str
    role: str
    status: str
    existing_account: bool


class InviteAcceptRequest(BaseModel):
    full_name: str = ""
    password: Optional[str] = None


class InviteAcceptResponse(BaseModel):
    message: str
    access_token: Optional[str] = None
    requires_login: bool = False


class TeamMemberOut(BaseModel):
    membership_id: str
    user_id: str
    email: str
    full_name: str
    role: str
    joined_at: datetime
