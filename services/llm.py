import os
from openai import AsyncOpenAI
import json
from schemas import EmailLLMResponse

# We initialize AsyncOpenAI so it doesn't block the FastAPI event loop
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

TRIAGE_PROMPT = """You are a highly intelligent personal executive assistant.
Your job is to read an incoming email and determine if it is URGENT.
An email is urgent ONLY if it falls into these categories:
1. A job interview invitation or scheduling request.
2. A direct client message regarding a contract, payment, or urgent deliverable.
3. An emergency from family or friends.

Newsletters, cold outreach, generic alerts, and social media notifications are NOT urgent.

Return a JSON object strictly matching this schema:
{
    "is_urgent": boolean,
    "reason": "1 sentence explaining why",
    "summary": "1-2 sentences summarizing the email content for a phone agent to read"
}
"""

async def triage_email(subject: str, sender: str, snippet: str) -> EmailLLMResponse:
    if not os.getenv("OPENAI_API_KEY"):
        print("WARNING: OPENAI_API_KEY not set. Defaulting to non-urgent.")
        return EmailLLMResponse(is_urgent=False, reason="No API Key", summary="N/A")

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": TRIAGE_PROMPT},
                {"role": "user", "content": f"From: {sender}\nSubject: {subject}\nSnippet: {snippet}"}
            ]
        )
        
        result_json = response.choices[0].message.content
        data = json.loads(result_json)
        return EmailLLMResponse(**data)
    except Exception as e:
        print(f"Error invoking OpenAI: {e}")
        # Fail open: assume not urgent if the API breaks
        return EmailLLMResponse(is_urgent=False, reason="API Error", summary="")
