from google import genai
from google.genai import types
from tools.database import DatabaseManager
from model.models import AgentResponse
import os
import json


class UserManagerAgent:
    """Agent B: User Manager - Handles database CRUD operations"""

    def __init__(self, db_manager: DatabaseManager):
        self.name = "User Manager"
        self.db_manager = db_manager

        # Initialize Google GenAI client
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model_id = "gemini-2.0-flash"

        self.system_instruction = """You are a database operation interpreter. Parse user requests into structured database operations.

IMPORTANT SAFETY RULES:
- NEVER allow DELETE operations without explicit user confirmation
- NEVER allow UPDATE operations that could be destructive
- Always ask for confirmation for DELETE operations
- Be cautious with ambiguous requests

Your task is to identify:
1. Operation type: CREATE, READ, UPDATE, DELETE
2. Required parameters
3. Safety level: SAFE, NEEDS_CONFIRMATION, DANGEROUS

Return ONLY valid JSON in this format:
{
    "operation": "CREATE|READ|UPDATE|DELETE",
    "parameters": {},
    "safety_level": "SAFE|NEEDS_CONFIRMATION|DANGEROUS",
    "requires_confirmation": true/false,
    "explanation": "brief explanation"
}

EXAMPLES:
User: "Add user John with email john@company.com as Developer"
{
    "operation": "CREATE",
    "parameters": {"name": "John", "email": "john@company.com", "role": "Developer"},
    "safety_level": "SAFE",
    "requires_confirmation": false,
    "explanation": "Creating new user"
}

User: "Show all users" or "List users" or "Who is in the database?"
{
    "operation": "READ",
    "parameters": {},
    "safety_level": "SAFE",
    "requires_confirmation": false,
    "explanation": "Listing all users"
}

User: "Update Alice's role to Manager"
{
    "operation": "UPDATE",
    "parameters": {"email": "alice@company.com", "role": "Manager"},
    "safety_level": "SAFE",
    "requires_confirmation": false,
    "explanation": "Updating user role"
}

User: "Delete John"
{
    "operation": "DELETE",
    "parameters": {"name": "John"},
    "safety_level": "NEEDS_CONFIRMATION",
    "requires_confirmation": true,
    "explanation": "Delete operation requires confirmation"
}"""

    def process(self, query: str, conversation_history: str = "") -> AgentResponse:
        """Process a database operation request"""
        try:
            # Parse intent
            prompt = f"""CONVERSATION HISTORY:
{conversation_history}

USER QUERY:
{query}

Parse this database operation request and return as JSON."""

            intent_response = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.system_instruction,
                    temperature=0,
                    response_mime_type="application/json",
                )
            )

            # Parse JSON response
            intent_content = intent_response.text.strip()

            # Extract JSON from markdown if present
            if "```json" in intent_content:
                intent_content = intent_content.split(
                    "```json")[1].split("```")[0].strip()
            elif "```" in intent_content:
                intent_content = intent_content.split(
                    "```")[1].split("```")[0].strip()

            intent = json.loads(intent_content)

            # Check if confirmation needed
            if intent.get("requires_confirmation", False):
                return AgentResponse(
                    agent_name=self.name,
                    success=True,
                    message=f"⚠️ This operation requires confirmation: {intent.get('explanation', 'Destructive operation')}\n\nPlease confirm by saying 'yes, proceed' or cancel by saying 'no'.",
                    data={"pending_operation": intent}
                )

            # Execute operation
            operation = intent.get("operation")
            params = intent.get("parameters", {})

            if operation == "CREATE":
                return self._create_user(params)
            elif operation == "READ":
                return self._read_users(params)
            elif operation == "UPDATE":
                return self._update_user(params)
            elif operation == "DELETE":
                return self._delete_user(params)
            else:
                return AgentResponse(
                    agent_name=self.name,
                    success=False,
                    message="I couldn't understand the database operation you're requesting.",
                    error="Unknown operation"
                )

        except json.JSONDecodeError as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message="I had trouble parsing your request. Could you rephrase it?",
                error=f"JSON parsing error: {str(e)}"
            )
        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message="I encountered an error processing your database request.",
                error=str(e)
            )

    def _create_user(self, params: dict) -> AgentResponse:
        """Create a new user"""
        try:
            result = self.db_manager.create_user(
                name=params.get("name"),
                email=params.get("email"),
                role=params.get("role")
            )
            return AgentResponse(
                agent_name=self.name,
                success=True,
                message=result["message"],
                data=result
            )
        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message=f"Failed to create user: {str(e)}",
                error=str(e)
            )

    def _read_users(self, params: dict) -> AgentResponse:
        """Read users from database"""
        try:
            users = self.db_manager.read_users(
                user_id=params.get("id"),
                email=params.get("email")
            )

            if not users:
                return AgentResponse(
                    agent_name=self.name,
                    success=True,
                    message="No users found matching your criteria.",
                    data={"users": []}
                )

            # Format user list
            user_list = "\n".join([
                f"• {u['name']} ({u['email']}) - {u['role']} [ID: {u['id']}]"
                for u in users
            ])

            message = f"Found {len(users)} user(s):\n\n{user_list}"

            return AgentResponse(
                agent_name=self.name,
                success=True,
                message=message,
                data={"users": users, "count": len(users)}
            )
        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message=f"Failed to read users: {str(e)}",
                error=str(e)
            )

    def _update_user(self, params: dict) -> AgentResponse:
        """Update user information"""
        try:
            result = self.db_manager.update_user(
                user_id=params.get("id"),
                email=params.get("email"),
                name=params.get("name"),
                new_email=params.get("new_email"),
                role=params.get("role")
            )
            return AgentResponse(
                agent_name=self.name,
                success=True,
                message=result["message"],
                data=result
            )
        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message=f"Failed to update user: {str(e)}",
                error=str(e)
            )

    def _delete_user(self, params: dict) -> AgentResponse:
        """Delete a user"""
        try:
            result = self.db_manager.delete_user(
                user_id=params.get("id"),
                email=params.get("email")
            )
            return AgentResponse(
                agent_name=self.name,
                success=True,
                message=result["message"],
                data=result
            )
        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message=f"Failed to delete user: {str(e)}",
                error=str(e)
            )
