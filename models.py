from sqlalchemy import Column, String, Boolean, DateTime
from datetime import datetime, timezone
from database import Base

class EmailRecord(Base):
    __tablename__ = "emails"

    id = Column(String, primary_key=True, index=True)
    subject = Column(String, nullable=False)
    sender = Column(String, nullable=False)
    snippet = Column(String, nullable=True)
    received_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_urgent = Column(Boolean, default=False)
    summary_sent = Column(Boolean, default=False)
    
    def __repr__(self):
        return f"<EmailRecord(id={self.id}, subject='{self.subject}')>"
