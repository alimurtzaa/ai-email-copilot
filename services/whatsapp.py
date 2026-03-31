import os
from twilio.rest import Client

def send_whatsapp_summary(summary_text: str):
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    to_number = os.getenv("YOUR_PHONE_NUMBER")
    from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    
    if not all([account_sid, auth_token, to_number, from_number]):
        print("WARNING: Twilio credentials missing. Skipping WhatsApp summary.")
        return
        
    try:
        client = Client(account_sid, auth_token)
        
        # Twilio WhatsApp numbers require the "whatsapp:" prefix
        if not to_number.startswith("whatsapp:"):
            to_number = f"whatsapp:{to_number}"
            
        message = client.messages.create(
            body=summary_text,
            from_=from_number,
            to=to_number
        )
        print(f"WhatsApp sent successfully: {message.sid}")
        return message
    except Exception as e:
        print(f"Error sending WhatsApp: {e}")
