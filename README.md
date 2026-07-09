# Smart Reception AI (Production-Grade SaaS)

Smart Reception AI is a production-ready AI Receptionist SaaS platform that automates clinic operations. It answers patient inquiries, schedules appointments, syncs contacts to HubSpot CRM, creates calendar events on Google Calendar, and updates administrators through a modern, high-fidelity React/Next.js dashboard.

---

## Key Features

1. **AI Voice Receptionist (Vapi AI)**: Answers phone calls naturally, manages appointment rosters, queries knowledge bases, and saves details.
2. **Hybrid Scheduling Engine (Google Calendar v3)**: Syncs bookings, updates calendar instances, checks for overlaps locally, and manages tokens.
3. **HubSpot CRM Integration**: Automatically syncs customer profiles, captures call logs, and registers call summaries.
4. **Knowledge Retrieval Engine (RAG)**: Uses OpenAI Embeddings and a thread-safe local JSON vector store to query uploaded PDFs/DOCX and answer FAQs.
5. **SMTP Notification Engine**: Automatically sends stylized HTML confirmation, reschedule, and cancellation emails.
6. **SaaS Dashboard (Next.js & Tailwind)**: Premium glassmorphism dark-mode console displaying charts, call ledgers, patient profiles, and logs.

---

## System Architecture

```mermaid
graph TD
    Caller[Patient Phone Caller] -->|Voice Inbound| Vapi[Vapi AI Voice Agent]
    Vapi -->|Webhook API Call| Webhook[FastAPI Webhook Controller]
    
    subgraph FastAPI Backend
        Webhook -->|Availability / Book| Cal[Calendar Service]
        Webhook -->|Search FAQ| RAG[RAG KB Service]
        Webhook -->|Call Completed| Log[Call Logger]
        
        Cal -->|Local Check| SQLite[(Local SQLite / PG DB)]
        RAG -->|Similarity Search| Index[Local JSON Vector Index]
        
        Log -->|Timeline Sync| HS[HubSpot Service]
        Cal -->|Event Create| GCal[Google Calendar Service]
        Cal -->|HTML Template| Email[SMTP Email Service]
    end
    
    subgraph Admin Console
        Dashboard[Next.js Frontend App] -->|REST API| FastAPI[FastAPI Routers]
    end
    
    FastAPI --> SQLite
```

---

## Quick Start (Local Run)

### 1. Backend Setup

1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Create and activate a python virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. A `backend/.env` file is already included with safe placeholder defaults, so the app runs out of the box. Edit it and fill in real credentials for whichever integrations you want live (anything left as a `your_..._here` placeholder runs in mock mode instead of failing):
   ```env
   DATABASE_URL=sqlite:///./smart_reception.db
   SECRET_KEY=generate-a-strong-jwt-key
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=1440

   OPENAI_API_KEY=your_openai_api_key_here

   VAPI_API_KEY=your_vapi_api_key_here
   VAPI_SECRET_KEY=your_vapi_webhook_secret_here

   HUBSPOT_ACCESS_TOKEN=your_hubspot_access_token_here

   GOOGLE_CALENDAR_CLIENT_ID=your_gcal_client_id_here
   GOOGLE_CALENDAR_CLIENT_SECRET=your_gcal_client_secret_here
   GOOGLE_CALENDAR_REFRESH_TOKEN=your_gcal_refresh_token_here

   # SMTP Settings
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASSWORD=your_app_password_here
   SMTP_FROM_EMAIL=your_email@gmail.com
   SMTP_FROM_NAME=Smart Reception AI
   ```
5. Seed the database (creates default admin `admin@smartreception.ai` / `admin123`, services, and doctors):
   ```bash
   python -m app.seed
   ```
6. Start the API server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### 2. Frontend Setup

1. Navigate to the `frontend/` directory:
   ```bash
   cd ../frontend
   ```
2. Install package dependencies:
   ```bash
   npm install
   ```
3. Copy environment config:
   ```bash
   # Make sure .env.local contains:
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```
4. Run the Next.js development server:
   ```bash
   npm run dev
   # Server runs at http://localhost:3000
   ```

---

## Testing the AI Voice Receptionist (Vapi)

The voice agent ("Emma") is configured entirely on [Vapi](https://vapi.ai)'s side, not in this repo — the backend only exposes a webhook (`POST /call/vapi-webhook`) that Vapi's cloud calls into during a live phone call. To test it end-to-end:

1. **Create a Vapi account** and grab your Private API Key from the dashboard.
2. **Expose your local backend publicly.** Vapi's servers can't reach `localhost`, so tunnel port 8000 (or whichever port you're running on) with a tool like `cloudflared tunnel --url http://localhost:8000` (no account needed) or `ngrok http 8000`.
3. **Create an assistant** (via the Vapi dashboard or the `POST https://api.vapi.ai/assistant` API) using:
   - The system prompt in [`prompts/assistant_instructions.txt`](prompts/assistant_instructions.txt) as `model.messages[0].content`.
   - Three function tools matching the handlers in `app/routers/calls.py`: `check_availability(date)`, `book_appointment(name, phone, email, date, time, service_name)`, and `search_knowledge_base(query)` — each with `server.url` set to `https://<your-tunnel>/call/vapi-webhook`.
   - A shared secret: set `VAPI_SECRET_KEY` in `.env` to a random string, and set that same value as a custom header (e.g. `x-webhook-secret`) in each tool's `server.headers` — the webhook rejects requests without a matching header once `VAPI_SECRET_KEY` is no longer the placeholder value.
4. **Attach a phone number** to the assistant (`POST https://api.vapi.ai/phone-number` with `provider: "vapi"` gives a free US trial number).
5. Call the number. Bookings made over the phone appear immediately in the dashboard's Appointments and Dashboard pages.

Note: free tunnel URLs are temporary — if the tunnel restarts, update the assistant's `server.url` (and the top-level assistant `server.url`, used for call-ended events) to match.

---

## Run with Docker Compose

To orchestrate the system in a production-like environment with PostgreSQL:

1. Build and run all services from the root folder:
   ```bash
   docker-compose up --build
   ```
2. Access the Admin Dashboard at `http://localhost:3000`.
3. Access the OpenAPI Swagger docs at `http://localhost:8000/docs`.

---

## Integration Tests

To run the API integration test suite:

1. Make sure you are in the `backend/` directory with the virtual environment active.
2. Install `pytest` (if not installed):
   ```bash
   pip install pytest httpx
   ```
3. Execute the tests:
   ```bash
   pytest
   ```
---

## Demo

Watch a complete walkthrough of the platform:

🎥 **Loom Demo:** https://www.loom.com/share/057ae0b11ee94d2598d3f8197428298a
