from google import genai
from google.genai import types
from tools.mcp_tools import MCPJiraTools
from model.models import AgentResponse
import os
import json


class TicketAgent:
    """Agent C: Ticket Master - Handles ticket creation using MCP"""

    def __init__(self, mcp_tools: MCPJiraTools):
        self.name = "Ticket Master"
        self.mcp_tools = mcp_tools

        # Initialize Google GenAI client
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model_id = "gemini-2.0-flash"

        self.system_instruction = """You are a ticket creation assistant. Extract ticket information from user messages.

Your task is to extract:
1. Title (brief, 5-200 chars)
2. Description (detailed, min 10 chars)
3. Priority (Low, Medium, High, Critical)

If the user's message is vague, create a reasonable title and description based on what they said.

Return ONLY valid JSON:
{
    "action": "create_ticket|list_tickets|get_ticket",
    "title": "Brief title",
    "description": "Detailed description",
    "priority": "Medium",
    "ticket_id": null
}

EXAMPLES:
User: "The VPN is not working"
{
    "action": "create_ticket",
    "title": "VPN Connection Issue",
    "description": "User reported that the VPN is not working. Unable to establish connection.",
    "priority": "High"
}

User: "Create a ticket for a bug in the dashboard"
{
    "action": "create_ticket",
    "title": "Dashboard Bug Report",
    "description": "Bug reported in the dashboard functionality. Further investigation needed.",
    "priority": "Medium"
}

User: "Show me recent tickets"
{
    "action": "list_tickets"
}"""

    def process(self, query: str, conversation_history: str = "") -> AgentResponse:
        """Process a ticket-related request"""
        try:
            # Extract ticket information
            prompt = f"""CONVERSATION HISTORY:
{conversation_history}

USER QUERY:
{query}

Extract ticket information and return as JSON."""

            extraction_response = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.system_instruction,
                    temperature=0,
                    response_mime_type="application/json",
                )
            )

            # Parse JSON
            content = extraction_response.text.strip()

            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            ticket_info = json.loads(content)
            action = ticket_info.get("action", "create_ticket")

            # Execute MCP tool
            if action == "create_ticket":
                result = self.mcp_tools.execute_tool(
                    tool_name="create_jira_ticket",
                    tool_input={
                        "title": ticket_info.get("title"),
                        "description": ticket_info.get("description"),
                        "priority": ticket_info.get("priority", "Medium")
                    }
                )
            elif action == "list_tickets":
                result = self.mcp_tools.execute_tool(
                    tool_name="list_jira_tickets",
                    tool_input={"limit": 10}
                )
            elif action == "get_ticket":
                result = self.mcp_tools.execute_tool(
                    tool_name="get_jira_ticket",
                    tool_input={"ticket_id": ticket_info.get("ticket_id")}
                )
            else:
                return AgentResponse(
                    agent_name=self.name,
                    success=False,
                    message="I couldn't understand what ticket action you want to perform.",
                    error="Unknown action"
                )

            if result.get("success"):
                # Format success message
                if action == "create_ticket":
                    data = result.get("data", {})
                    message = (
                        f"✅ Ticket created successfully!\n\n"
                        f"**Ticket ID:** {data.get('ticket_id')}\n"
                        f"**Title:** {data.get('title')}\n"
                        f"**Priority:** {data.get('priority')}\n"
                        f"**Status:** {data.get('status', 'Open')}\n\n"
                        f"Your issue has been logged and will be reviewed by the IT team."
                    )
                elif action == "list_tickets":
                    tickets = result.get("data", {}).get("tickets", [])
                    if tickets:
                        ticket_list = "\n".join([
                            f"• {t['ticket_id']}: {t['title']} [{t['priority']}]"
                            for t in tickets
                        ])
                        message = f"Found {len(tickets)} ticket(s):\n\n{ticket_list}"
                    else:
                        message = "No tickets found."
                else:
                    message = result.get(
                        "message", "Operation completed successfully")

                return AgentResponse(
                    agent_name=self.name,
                    success=True,
                    message=message,
                    data=result.get("data")
                )
            else:
                return AgentResponse(
                    agent_name=self.name,
                    success=False,
                    message=f"Failed to process ticket: {result.get('error', 'Unknown error')}",
                    error=result.get("error")
                )

        except json.JSONDecodeError as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message="I had trouble understanding your ticket request. Could you rephrase it?",
                error=f"JSON parsing error: {str(e)}"
            )
        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message="I encountered an error while processing your ticket request.",
                error=str(e)
            )
