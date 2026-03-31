from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class EmailWebhookPayload(BaseModel):
    id: str
    subject: str
    sender: str
    snippet: Optional[str] = ""
    received_at: Optional[datetime] = None

class PubSubMessage(BaseModel):
    data: str
    messageId: str
    publishTime: str

class PubSubNotification(BaseModel):
    message: PubSubMessage
    subscription: str

class EmailLLMResponse(BaseModel):
    is_urgent: bool
    reason: str
    summary: str
