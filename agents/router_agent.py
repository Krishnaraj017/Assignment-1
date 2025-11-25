from google import genai
from google.genai import types
from model.models import RouterDecision
import os
import json


class RouterAgent:
    """Orchestrator/Router - Routes queries to appropriate agents"""

    def __init__(self):
        self.name = "Router"

        # Initialize Google GenAI client
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model_id = "gemini-2.0-flash"

        self.routing_system_instruction = """You are an intelligent routing system for an IT Support system. Analyze user queries and route them to the appropriate agent.

AVAILABLE AGENTS:
1. **policy_expert** - Answers questions about company IT policies (VPN, passwords, hardware, remote work, etc.)
2. **user_manager** - Manages employee database (create, read, update, delete users)
3. **ticket_master** - Creates support tickets for bugs, issues, or escalations
4. **general** - For greetings, general conversation, or unclear queries

ROUTING RULES:
- If asking ABOUT policies → policy_expert
- If managing USER DATA (add/update/delete/list users) → user_manager
- If reporting PROBLEMS or explicitly asking to CREATE A TICKET → ticket_master
- If greeting or general chat → general

Return ONLY valid JSON:
{
    "selected_agent": "policy_expert|user_manager|ticket_master|general",
    "reasoning": "brief explanation",
    "confidence": 0.0-1.0
}

EXAMPLES:
Query: "What's the VPN password policy?"
{
    "selected_agent": "policy_expert",
    "reasoning": "Asking about VPN password policy",
    "confidence": 0.95
}

Query: "Add a new user Alice with email alice@company.com"
{
    "selected_agent": "user_manager",
    "reasoning": "Request to add a new user to database",
    "confidence": 0.98
}

Query: "The dashboard is broken, please create a ticket"
{
    "selected_agent": "ticket_master",
    "reasoning": "Reporting a bug and explicitly requesting ticket creation",
    "confidence": 0.99
}

Query: "Hello, how are you?"
{
    "selected_agent": "general",
    "reasoning": "General greeting",
    "confidence": 1.0
}"""

        self.general_system_instruction = """You are a helpful IT Support assistant. Respond to general queries, greetings, and unclear requests.

If the user's intent is unclear, politely ask for clarification and mention what you can help with:
- Answer questions about company IT policies
- Manage employee database (add, update, view users)
- Create support tickets for issues

Keep responses friendly and professional."""

    def route(self, query: str, conversation_history: str = "") -> RouterDecision:
        """Route a query to the appropriate agent"""
        try:
            prompt = f"""CONVERSATION HISTORY:
{conversation_history}

USER QUERY:
{query}

Analyze and route this query to the appropriate agent. Return only JSON."""

            response = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.routing_system_instruction,
                    temperature=0,
                    response_mime_type="application/json",
                )
            )

            # Parse JSON
            content = response.text.strip()

            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            decision_dict = json.loads(content)

            return RouterDecision(
                selected_agent=decision_dict.get("selected_agent", "general"),
                reasoning=decision_dict.get(
                    "reasoning", "No reasoning provided"),
                confidence=decision_dict.get("confidence", 0.5)
            )

        except Exception as e:
            print(f"Routing error: {e}")
            # Default to general agent on error
            return RouterDecision(
                selected_agent="general",
                reasoning=f"Routing failed, defaulting to general: {str(e)}",
                confidence=0.3
            )

    def handle_general(self, query: str, conversation_history: str = "") -> str:
        """Handle general queries"""
        try:
            prompt = f"""CONVERSATION HISTORY:
{conversation_history}

USER QUERY:
{query}"""

            response = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.general_system_instruction,
                    temperature=0.7,
                    max_output_tokens=512,
                )
            )

            return response.text
        except Exception as e:
            return "I'm having trouble processing your request right now. Please try again."
