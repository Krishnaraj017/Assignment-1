from pydantic import BaseModel, Field, validator
from typing import Optional, Literal
from datetime import datetime


class UserModel(BaseModel):
    """Model for user data validation"""
    id: Optional[int] = None
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(...,
                       pattern=r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')
    role: str = Field(..., min_length=1, max_length=50)

    @validator('email')
    def email_must_be_lowercase(cls, v):
        return v.lower()


class TicketModel(BaseModel):
    """Model for Jira ticket creation"""
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10)
    priority: Literal["Low", "Medium", "High",
                      "Critical"] = Field(default="Medium")
    created_at: datetime = Field(default_factory=datetime.now)
    ticket_id: Optional[str] = None


class AgentResponse(BaseModel):
    """Model for agent responses"""
    agent_name: str
    success: bool
    message: str
    data: Optional[dict] = None
    error: Optional[str] = None


class ConversationMessage(BaseModel):
    """Model for conversation history"""
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    session_id: str


class RouterDecision(BaseModel):
    """Model for router decision"""
    selected_agent: Literal["policy_expert",
                            "user_manager", "ticket_master", "general"]
    reasoning: str
    confidence: float = Field(ge=0.0, le=1.0)
