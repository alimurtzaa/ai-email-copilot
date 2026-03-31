# 📧 Personal AI Email Assistant: End-to-End Setup Guide

This project is a high-performance, event-driven AI agent that monitors your Gmail inbox. It uses **OpenAI** for triage, **Retell AI** for voice calls, and **Twilio** for WhatsApp summaries.

---

## 🏗️ How it Works (The Pipeline)
1. **Gmail Notification:** A new email arrives. Google Cloud Pub/Sub sends a "Push" notification to your backend.
2. **Backend Processing:** FastAPI (via `main.py`) receives the notification, decodes the history ID, and fetches the email details (Subject, Sender, Snippet) using the Gmail API.
3. **LLM Triage:** the `gpt-4o-mini` model reads the email and determines if it is **URGENT** (Job interviews, client emergencies, etc.).
4. **Action:**
   - **Urgent:** Triggers an immediate, human-like voice call to your phone via Retell AI.
   - **Normal:** Saves the record to a local SQLite database for later.
5. **Nightly Summary:** Once a day (triggered by a cron job), the system gathers all non-urgent emails and sends a bulleted summary to your WhatsApp.

### 🗺️ Project Logic (Data Flow)

```mermaid
flowchart TD
    %% Define Styles
    classDef trigger fill:#f9f,stroke:#333,stroke-width:2px;
    classDef process fill:#bbf,stroke:#333,stroke-width:1px;
    classDef ai fill:#dfd,stroke:#333,stroke-width:2px;
    classDef storage fill:#ffd,stroke:#333,stroke-width:1px;
    classDef action fill:#f96,stroke:#333,stroke-width:2px;

    %% Main Flow
    Start[<b>New Email Arrives</b>]:::trigger --> PubSub[GCP Pub/Sub Notification]
    PubSub --> Webhook[FastAPI Webhook: /webhook/email]
    
    subgraph BackgroundTask [Background Processing]
        direction TB
        Fetch[Fetch Details via Gmail API] --> Triage[<b>AI Triage: GPT-4o-mini</b>]:::ai
        Triage --> SaveDB[Save to SQLite Database]:::storage
    end

    Webhook --> BackgroundTask

    %% Action Logic
    SaveDB --> Decision{Is it Urgent?}
    Decision -- Yes --> Call[<b>Retell AI: Voice Call</b>]:::action
    Decision -- No --> Idle[Wait for Daily Summary]

    %% Cron Flow
    Cron[<b>Daily Cron Trigger</b>]:::trigger --> FetchDB[Query Normal Emails from DB]
    FetchDB --> AISummary[<b>AI: Generate Summary</b>]:::ai
    AISummary --> WhatsApp[<b>Twilio: Send WhatsApp Message</b>]:::action
    WhatsApp --> MarkSent[Mark as Summary Sent]:::storage

    %% Relationships
    Call -.-> User((User))
    WhatsApp -.-> User
```

---

## 🛠️ Step 1: Account Setup & API Keys

### 1.1 Google Cloud Platform (GCP)
- **Create a Project:** Name it (e.g., `ai-email-assistant`).
- **Enable APIs:** Enable **Gmail API** and **Pub/Sub API**.
- **OAuth Consent Screen:**
  - Set to **External**.
  - Add your own email to the **Test Users** list (CRITICAL).
- **Credentials:**
  - Create an **OAuth 2.0 Client ID** (Desktop App).
  - Download the JSON and save it in your project root as `credentials.json`.

### 1.2 Retell AI (Voice Agent)
- **API Key:** Copy from the dashboard.
- **Agent:** Create an agent and copy the `Agent ID`.
- **Phone Number:** Purchase a number (or bring your own via Twilio) and add it to `RETELL_FROM_NUMBER`.
- **Prompt:** In the Retell Dashboard, set your agent's system prompt to use the `{{email_summary}}` dynamic variable.

### 1.3 Twilio (WhatsApp)
- **Join Sandbox:** Go to the Messaging tab and join the WhatsApp Sandbox by sending the "join XXX" text to the number provided.
- **Credentials:** Copy your `Account SID` and `Auth Token`.

### 1.4 OpenAI
- Create an API key with access to `gpt-4o-mini`.

---

## 💻 Step 2: Local Installation

1. **Install Python 3.10+** (if not already installed).
2. **Clone & Setup Virtual Env:**
   ```bash
   git clone <your-repo>
   cd ai-email-copilot
   python -m venv venv
   ./venv/Scripts/activate  # Windows
   source venv/bin/activate # Mac/Linux
   ```
3. **Install Packages:**
   ```bash
   pip install -r requirements.txt
   ```

---

> [!WARNING]
> The following files are sensitive and are excluded from Git via `.gitignore`. You **must** create/download them manually for the project to work.

## ⚙️ Step 3: Configure `.env`
Create a `.env` file in the root directory (you can use `.env.example` as a template) and fill it with your credentials:

```env
# Google Cloud
GOOGLE_CLOUD_PROJECT_ID=your-project-id
PUBSUB_TOPIC_NAME=incoming-emails
PUBSUB_VERIFICATION_TOKEN=your_secure_random_token

# OpenAI
OPENAI_API_KEY=sk-proj-xxxx

# Retell AI
RETELL_API_KEY=key_xxxx
RETELL_AGENT_ID=agent_xxxx
YOUR_PHONE_NUMBER=+1234567890
RETELL_FROM_NUMBER=+10987656321

# Twilio
TWILIO_ACCOUNT_SID=ACxxxx
TWILIO_AUTH_TOKEN=xxxx
TWILIO_WHATSAPP_NUMBER=whatsapp:+14655239686
```

---

## 🔑 Step 4: Authentication & Activation

### 4.1 Authenticate Gmail
Run the auth script. It will open your browser.
```bash
python auth_gmail.py
```
> [!IMPORTANT]
> Since the app is unverified, click **Advanced** -> **Go to [Project Name] (unsafe)** to continue. This will save a `token.json` file to your folder.

### 4.2 Start the "Watch"
This command tells Google to start forwarding email events to your Pub/Sub topic.
```bash
python watch_gmail.py
```
*Note: This expires every 7 days. You'll need to re-run this script weekly or automate it.*

---

## 🌐 Step 5: The Public Webhook Bridge
Google Cloud requires a public `https` URL to send notifications.

1. **Open ngrok:**
   ```bash
   ngrok http 8000
   ```
2. **Update GCP Subscription:** 
   Go to your Pub/Sub Subscription settings and update the **Push Endpoint** to:
   `https://YOUR_NGROK_ID.ngrok-free.app/webhook/email?token=your_secure_random_token`

---

## 🚀 Step 6: Run & Test

### Start the server:
```bash
uvicorn main:app --reload
```

### Case 1: Urgent Email (Voice Call)
Send an email to yourself from another account.
- **Subject:** URGENT: The servers are down!
- **Result:** You should receive a phone call within 5 seconds. The AI will summarize the email to you over the phone.

### Case 2: Normal Email (Database Only)
Send a regular newsletter or "Hi" email.
- **Result:** The server will log "Notification received", but no call will be made. Check your `emails.db` using a SQLite viewer to see the record.

### Case 3: Nightly WhatsApp Summary
Trigger the daily summary manually:
```bash
curl -X POST "http://localhost:8000/cron/summary"
```
- **Result:** You will receive a WhatsApp message containing a 2-paragraph summary of all non-urgent emails from the last 24 hours.

---

## ❓ Troubleshooting FAQ

### "Access blocked: This app has not completed verification"
- **Solution:** Add your email to the **Test Users** list in the Google OAuth Consent Screen.

### "Error sending WhatsApp: 63007 From address not found"
- **Solution:** Double-check your `TWILIO_WHATSAPP_NUMBER` in `.env`. Ensure it exactly matches the number in your Twilio Sandbox Console.

### "Notification received" but no call or database entry?
- **Solution:** Check your OpenAI billing or API key. If the AI triage fails, the app might exit the background task silently. Review the terminal logs for `Error invoking OpenAI`.

### My Ngrok URL changed!
- **Solution:** Every time you restart ngrok without a paid account, you must update the **Push Endpoint URL** in the Google Cloud Pub/Sub console.
