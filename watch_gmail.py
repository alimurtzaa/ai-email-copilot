import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

def main():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        print("Error: token.json not found or invalid. Please run python auth_gmail.py first.")
        return

    try:
        service = build('gmail', 'v1', credentials=creds)
        
        project_id = os.getenv("GOOGLE_CLOUD_PROJECT_ID")
        topic_name = os.getenv("PUBSUB_TOPIC_NAME", "incoming-emails")
        
        if not project_id:
            print("Error: GOOGLE_CLOUD_PROJECT_ID not set in .env")
            return

        request = {
            'labelIds': ['INBOX'],
            'topicName': f'projects/{project_id}/topics/{topic_name}'
        }
        
        # Start watching
        response = service.users().watch(userId='me', body=request).execute()
        
        print(f"Gmail watch started successfully!")
        print(f"History ID: {response.get('historyId')}")
        print(f"Expiration: {response.get('expiration')}")
        print("\nNote: The watch expires every 7 days. You'll need to run this script again or automate it.")

    except Exception as error:
        print(f'An error occurred: {error}')

if __name__ == '__main__':
    main()
