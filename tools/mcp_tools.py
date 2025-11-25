from typing import Dict, Any, Optional
from datetime import datetime
import json
import uuid
from model.models import TicketModel
from pydantic import ValidationError


class MCPJiraTools:
    """
    Model Context Protocol (MCP) implementation for Jira ticket management.
    This follows MCP structure with tool definitions and execution handlers.
    """

    def __init__(self):
        self.tickets = []  # In-memory ticket storage (mock Jira)
        self.tool_definitions = self._get_tool_definitions()

    def _get_tool_definitions(self) -> list:
        """Define MCP-compliant tool schemas"""
        return [
            {
                "name": "create_jira_ticket",
                "description": "Create a new Jira ticket for bug reports or feature requests",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Brief title of the issue (5-200 characters)"
                        },
                        "description": {
                            "type": "string",
                            "description": "Detailed description of the issue (minimum 10 characters)"
                        },
                        "priority": {
                            "type": "string",
                            "enum": ["Low", "Medium", "High", "Critical"],
                            "description": "Priority level of the ticket",
                            "default": "Medium"
                        }
                    },
                    "required": ["title", "description"]
                }
            },
            {
                "name": "list_jira_tickets",
                "description": "List all created tickets",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of tickets to return",
                            "default": 10
                        }
                    }
                }
            },
            {
                "name": "get_jira_ticket",
                "description": "Get details of a specific ticket by ID",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "ticket_id": {
                            "type": "string",
                            "description": "The ticket ID to retrieve"
                        }
                    },
                    "required": ["ticket_id"]
                }
            }
        ]

    def get_tools(self) -> list: 
        """Return tool definitions for MCP integration"""
        return self.tool_definitions

    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool based on MCP protocol"""
        if tool_name == "create_jira_ticket":
            return self.create_ticket(
                title=tool_input.get("title"),
                description=tool_input.get("description"),
                priority=tool_input.get("priority", "Medium")
            )
        elif tool_name == "list_jira_tickets":
            return self.list_tickets(limit=tool_input.get("limit", 10))
        elif tool_name == "get_jira_ticket":
            return self.get_ticket(ticket_id=tool_input.get("ticket_id"))
        else:
            return {
                "success": False,
                "error": f"Unknown tool: {tool_name}"
            }

    def create_ticket(self, title: str, description: str, priority: str = "Medium") -> Dict[str, Any]:
        """Create a new Jira ticket"""
        try:
            # Validate using Pydantic model
            ticket = TicketModel(
                title=title,
                description=description,
                priority=priority,
                ticket_id=f"IT-{len(self.tickets) + 1001}"
            )

            # Store ticket
            ticket_dict = ticket.model_dump()
            ticket_dict['created_at'] = ticket_dict['created_at'].isoformat()
            self.tickets.append(ticket_dict)

            # Mock API call to Jira (in production, this would be actual API call)
            self._mock_jira_api_call(ticket_dict)

            return {
                "success": True,
                "message": f"Ticket {ticket.ticket_id} created successfully",
                "data": {
                    "ticket_id": ticket.ticket_id,
                    "title": ticket.title,
                    "priority": ticket.priority,
                    "status": "Open",
                    "created_at": ticket.created_at.isoformat()
                }
            }

        except ValidationError as e:
            return {
                "success": False,
                "error": f"Validation error: {e.errors()}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to create ticket: {str(e)}"
            }

    def list_tickets(self, limit: int = 10) -> Dict[str, Any]:
        """List all tickets"""
        try:
            tickets_to_return = self.tickets[-limit:] if len(
                self.tickets) > limit else self.tickets

            return {
                "success": True,
                "message": f"Retrieved {len(tickets_to_return)} tickets",
                "data": {
                    "tickets": tickets_to_return,
                    "total": len(self.tickets)
                }
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to list tickets: {str(e)}"
            }

    def get_ticket(self, ticket_id: str) -> Dict[str, Any]:
        """Get a specific ticket by ID"""
        try:
            ticket = next(
                (t for t in self.tickets if t['ticket_id'] == ticket_id), None)

            if ticket:
                return {
                    "success": True,
                    "message": f"Retrieved ticket {ticket_id}",
                    "data": ticket
                }
            else:
                return {
                    "success": False,
                    "error": f"Ticket {ticket_id} not found"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to get ticket: {str(e)}"
            }

    def _mock_jira_api_call(self, ticket_data: Dict[str, Any]) -> None:
        """
        Mock Jira API call. In production, this would be:
        
        response = requests.post(
            f"{JIRA_URL}/rest/api/2/issue",
            auth=(JIRA_USER, JIRA_TOKEN),
            json={
                "fields": {
                    "project": {"key": "IT"},
                    "summary": ticket_data['title'],
                    "description": ticket_data['description'],
                    "priority": {"name": ticket_data['priority']},
                    "issuetype": {"name": "Bug"}
                }
            }
        )
        """
        print(f"[MOCK JIRA API] Creating ticket: {ticket_data['ticket_id']}")
        print(f"  Title: {ticket_data['title']}")
        print(f"  Priority: {ticket_data['priority']}")
