from fastapi import FastAPI
from contextlib import asynccontextmanager
import os
import base64
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from database import engine, Base
import models
from dotenv import load_dotenv

# Load environment variables early
load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create database tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Clean up database engine
    await engine.dispose()

app = FastAPI(
    title="Personal AI Email Assistant",
    description="Monitors incoming emails, trips a voice caller for urgencies, and sends WhatsApp daily summaries.",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/health")
async def health_check():
    return {"status": "ok", "message": "Email Assistant is running"}

import os
from database import get_db
from models import EmailRecord
from schemas import EmailWebhookPayload, PubSubNotification
from fastapi import Request, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone, timedelta
from services.llm import triage_email
from services.voice import trigger_retell_call
from services.whatsapp import send_whatsapp_summary
from openai import AsyncOpenAI

def get_gmail_service():
    """Helper to get an authenticated Gmail service."""
    if not os.path.exists('token.json'):
        return None
    creds = Credentials.from_authorized_user_file('token.json', ['https://www.googleapis.com/auth/gmail.modify'])
    return build('gmail', 'v1', credentials=creds)

async def fetch_email_details(message_id: str):
    """Fetches Subject, Sender, and Snippet from Gmail API."""
    service = get_gmail_service()
    if not service:
        return None
    
    try:
        message = service.users().messages().get(userId='me', id=message_id).execute()
        headers = message.get('payload', {}).get('headers', [])
        
        subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), "No Subject")
        sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), "Unknown Sender")
        snippet = message.get('snippet', "")
        
        return {
            "id": message_id,
            "subject": subject,
            "sender": sender,
            "snippet": snippet
        }
    except Exception as e:
        print(f"Error fetching email details: {e}")
        return None

@app.post("/webhook/email")
async def email_webhook(
    notification: PubSubNotification,
    background_tasks: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Called by Google Cloud Pub/Sub when a new email arrives.
    """
    # 1. Verification token check
    token = request.query_params.get("token")
    if os.getenv("PUBSUB_VERIFICATION_TOKEN") and token != os.getenv("PUBSUB_VERIFICATION_TOKEN"):
        raise HTTPException(status_code=403, detail="Invalid token")

    # 2. Decode the Pub/Sub data
    try:
        decoded_data = base64.b64decode(notification.message.data).decode('utf-8')
        data_json = json.loads(decoded_data)
        history_id = data_json.get("historyId")
        email_address = data_json.get("emailAddress")
        print(f"Notification received for {email_address}, historyId: {history_id}")
    except Exception as e:
        print(f"Error decoding Pub/Sub data: {e}")
        return {"status": "error", "message": "Invalid data format"}

    async def process_latest_emails():
        service = get_gmail_service()
        if not service:
            print("No Gmail service available (token.json missing?)")
            return

        # Fetch history to find what changed
        try:
            # We fetch history starting from this historyId. 
            # In a real app, you'd store the LAST historyId seen.
            # For this side project, we'll just fetch the latest messages.
            results = service.users().messages().list(userId='me', maxResults=1).execute()
            messages = results.get('messages', [])
            
            for msg_meta in messages:
                msg_id = msg_meta['id']
                
                # Check if we already processed this message
                stmt = select(EmailRecord).where(EmailRecord.id == msg_id)
                exists = await db.execute(stmt)
                if exists.scalar():
                    continue

                # Fetch full details
                details = await fetch_email_details(msg_id)
                if not details:
                    continue

                # Triage
                verdict = await triage_email(details['subject'], details['sender'], details['snippet'])
                
                # Save
                db_email = EmailRecord(
                    id=details['id'],
                    subject=details['subject'],
                    sender=details['sender'],
                    snippet=details['snippet'],
                    is_urgent=verdict.is_urgent,
                    summary_sent=False
                )
                db.add(db_email)
                await db.commit()

                # Trigger Call
                if verdict.is_urgent:
                    phone_number = os.getenv("YOUR_PHONE_NUMBER")
                    if phone_number:
                        await trigger_retell_call(phone_number, verdict.summary)
        except Exception as e:
            print(f"Error in background processing: {e}")

    background_tasks.add_task(process_latest_emails)
    return {"status": "received"}

@app.post("/cron/summary")
async def generate_nightly_summary(db: AsyncSession = Depends(get_db)):
    """
    Triggered by a cron scheduler (e.g. cron-job.org or local cron) at 9:00 PM.
    """
    # 1. Fetch all un-summarized, non-urgent emails from the last 24h
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    result = await db.execute(
        select(EmailRecord).where(
            EmailRecord.summary_sent == False,
            EmailRecord.is_urgent == False,
            EmailRecord.received_at >= cutoff
        )
    )
    emails = result.scalars().all()
    
    if not emails:
        return {"status": "no_emails_to_summarize"}

    # 2. Compile text to summarize
    compiled_text = "\\n".join([f"- From {e.sender}: {e.subject}" for e in emails])
    
    # 3. Call LLM for short bulleted summary
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = "Summarize the following emails loosely. Keep it under 2 short paragraphs suitable for WhatsApp:\\n" + compiled_text
    
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a concise AI assistant."},
                {"role": "user", "content": prompt}
            ]
        )
        final_summary = response.choices[0].message.content
        
        # 4. Send via Twilio WhatsApp
        send_whatsapp_summary(f"🌙 Your Nightly Email Summary:\\n\\n{final_summary}")
        
        # 5. Mark as sent
        for e in emails:
            e.summary_sent = True
        await db.commit()
    except Exception as e:
        print(f"Error during summary: {e}")
        return {"status": "error", "message": str(e)}

    return {"status": "summary_sent", "count": len(emails)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
