import os
from dotenv import load_dotenv
from services.whatsapp import send_whatsapp_summary

# Load environment variables from .env
load_dotenv()

def test():
    print("🚀 Sending test WhatsApp message...")
    result = send_whatsapp_summary("✅ Testing your AI Email Assistant WhatsApp integration! If you see this, it works.")
    
    if result:
        print(f"Success! Message SID: {result.sid}")
    else:
        print("Failed. Check your .env file and ensure you joined the Twilio Sandbox.")

if __name__ == "__main__":
    test()
