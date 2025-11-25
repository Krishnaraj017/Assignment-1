---------------------📘 IT Support Multi-Agent System (MAS)-------------------------

An intelligent multi-agent IT Support system powered by Google Agent SDK (Gemini), RAG, SQLite, MCP (Model Context Protocol), Redis, and Streamlit.

The system intelligently routes user queries to specialized agents using an orchestrator.

--------------------🚀 Overview----------------------------------

This project implements a fully autonomous IT Support Orchestrator composed of:

Router Agent – Intent classification using Gemini

Policy Agent (RAG) – Answers policy questions using Qdrant vector search

User Manager (CRUD) – Natural language → Structured JSON → SQL operations

Ticket Master (MCP) – Creates / lists / fetches Jira-style tickets

Memory Manager (Redis) – Long-term conversation storage

Streamlit UI – Interactive chatbot interface


----------------------------🧠 System Architecture------------------------------------

The orchestrator handles all incoming user messages and routes them based on intent.

🔹 Components
-Component-	            -Description-
Streamlit UI	        Front-end chat interface
Orchestrator	        Central controller connecting everything
RouterAgent	            Gemini-based intent classifier
PolicyAgent	            RAG expert (Qdrant + policy.txt)
UserManagerAgent        Database CRUD interpreter
TicketAgent	            MCP-compliant ticket creation
MemoryManager	        Redis-based memory system
Qdrant	                Vector DB storing policy embeddings
SQLite (users.db)     	Local database of user records

---------------------------🔄 System Flow Diagram---------------------------------

Below is the full system flow:

User (Streamlit UI)
        │
        ▼
Orchestrator ───► RouterAgent (Gemini Intent Classification)
        │
        ├──► PolicyAgent (RAG + Qdrant)
        ├──► UserManagerAgent (CRUD + SQLite)
        ├──► TicketAgent (MCP Jira Tools)
        │
        ▼
MemoryManager (Redis)
        │
        ▼
User (Streamlit UI)


-----------------------------🧩 Agent Responsibilities------------------------------------------
1️⃣ Router Agent (Intent Classifier)

Uses Gemini 2.0 Flash to classify user intent into:

policy_expert

user_manager

ticket_master

general

2️⃣ Policy Agent (RAG)

Reads policy.txt

Splits into chunks

Embeds using fastembed

Stores in Qdrant

Retrieves top matches

Gemini generates final policy answer

3️⃣ User Manager Agent (CRUD)

Converts natural language into structured JSON:

{
  "operation": "CREATE",
  "parameters": {"name": "Alice", "email": "alice@company.com"}
}


Executes against users.db using SQLite with SQL injection protection.

4️⃣ Ticket Agent (MCP Tools)

Extracts ticket metadata:

{
  "action": "create_ticket",
  "title": "VPN not working",
  "priority": "High"
}


Uses MCP-compliant tools to create/list/get tickets.

Supports:

create_jira_ticket

list_jira_tickets

get_jira_ticket

(Mocked Jira integration included — real Jira can be plugged in.)

5️⃣ Memory Manager (Redis)

Stores:

Conversation history

Session summaries

Context passed to LLM


==================================🔧 Installation================================

1. Create & Activate Virtual Environment
Windows (PowerShell)
python -m venv venv
venv\Scripts\activate

macOS / Linux
python3 -m venv venv
source venv/bin/activate


2. Install Dependencies
pip install --upgrade pip
pip install -r requirements.txt

3. Environment Variables (.env)(Exposed only for demo purpose)

GROQ_API_KEY=
REDIS_URL=
host=
port=11505
username='default'
REDIS_PASSWORD='
QDRANT_API_URL=
QDRANT_API_KEY=
GOOGLE_API_KEY = 

4.Run - streamlit run streamlit_app.py





# 🐳 Running with Docker
# Build:
# docker compose build

# Run:
# docker compose up
# Services included:

# App container

# Redis

# Qdrant

# Neo4j (optional)

# Streamlit runs on:

# 👉 http://localhost:8501

🧪 Example User Queries
1] Policy

"What is the VPN password policy?"

"How often do passwords expire?"

2] User Management

"Add user John with email john@example.com
"

"Show all users"

"Update Alice’s role to Manager"

Tickets

"Create a ticket: Dashboard is not loading"

3] "List my recent tickets"

🏆 Key Features

✔ Multi-agent LLM architecture

✔ Google Agent SDK routing

✔ Policy RAG with Qdrant

✔ Intelligent CRUD with SQLite

✔ MCP-based Ticket Tools

✔ Redis memory system

✔ Full Docker support

✔ Clean modular design


-------------------- Future Enhancements------------------------
1️] Real Jira Integration (Production-Ready MCP Tool)

Currently, the system uses a mock Jira MCP tool.
Future enhancement:

Integrate with Atlassian Jira Cloud REST API

Support:

Ticket creation

Ticket comments

Status updates

Attachments

User assignment

This turns the TicketAgent into a fully production-ready escalation tool.

2️] Add Authentication & Role-Based Access Control (RBAC)

To support multiple employees:

Login via email/OTP or OAuth (Google Workspace)

Roles:

Employee

Manager

Admin / IT Support

Restrict operations (e.g., DELETE only for admins)

3️] Add Neo4j Graph Database (Org Chart + User Relationships)

Neo4j can help with:

Finding manager relationships

Understanding department hierarchy

Suggesting ticket escalation paths

Querying “Who does Alice report to?”

4️] Automatic Reasoning Summaries (Long-term Memory)

Enhance Redis memory by:

Storing LLM-generated session summaries

Enabling context compression

Persisting important user preferences

This reduces token usage and improves accuracy over long sessions.

5️] Streaming Responses from Gemini

Enable real-time token streaming in Streamlit for:

Faster perceived response

Better user experience

Lower latency with Flash models

6️] Advanced RAG: Multi-File Policy Support

Instead of a single policy.txt, support:

PDFs

HR policy docs

Networking guidelines

Onboarding manuals

Internal runbooks (SOPs)

Use:

PDF loaders

HTML/Text loaders

Chunking with metadata (department, version, section)

7️] Observability & Monitoring

Add telemetry:

OpenTelemetry traces

Logs for each agent

Performance dashboard

Prometheus metrics for latency, cost, and throughput

8️] Caching Layer for Embeddings + Qdrant Queries

To reduce cost and speed up RAG:

Cache embeddings for repeated queries

Cache top Qdrant search results

Cache policy responses

9️] Production Deployment (Kubernetes or ECS)

Scale agents independently:

Deploy microservices:

LLM Orchestrator

Policy RAG API

User DB API

Ticket API (MCP)

Use:

Kubernetes

Docker Swarm

AWS ECS + Fargate

Add autoscaling and load balancing.

10] Add Audio / Voice Mode for IT Support

Use:

Speech-to-text (Google S2T)

Text-to-speech (Gemini or Azure TTS)

Users can speak IT issues (common in support systems).

11] Replace SQLite with PostgreSQL

Move from local DB to cloud DB:

PostgreSQL or MySQL

Support migrations

Concurrent access

Better scalability

Use Prisma, SQLAlchemy, or Alembic.

1️2️] Add an Admin Dashboard

An internal UI for IT team:

View all users

View all tickets (with filters)

Approve/deny requests

Policy editor (update policy.txt dynamically)

View agent reasoning logs

Built with:

Streamlit

React

Next.js (optional)

1️3️] Add Email & Slack Notifications

When a ticket is created:

Notify IT team via Slack/Teams

Send email to requester

Send escalation alerts

Integrate with:

Slack API

Microsoft Teams Webhook

SendGrid / Gmail API

1️4️] Agent Replay + Audit Log

Store:

Full agent reasoning

Router decisions

Ticket creation logs

CRUD changes

Useful for debugging and audits.

1️5️] Fine-tuned Internal Model (Optional)

Train a small model on:

Historical IT tickets

Company policies

Internal jargon

Improves classification + accuracy.