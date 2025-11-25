from google import genai
from google.genai import types
from rag_manager import RAGManager
from model.models import AgentResponse
import os


class PolicyAgent:
    """Agent A: Policy Expert - Handles company policy queries using RAG"""

    def __init__(self, rag_manager: RAGManager):
        self.name = "Policy Expert"
        self.rag_manager = rag_manager

        # Initialize Google GenAI client
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model_id = "gemini-2.0-flash"

        self.system_instruction = """You are a helpful IT Policy Expert assistant. Your role is to answer questions about company IT policies accurately and clearly.

INSTRUCTIONS:
- Use the provided policy context to answer questions
- Be accurate and cite specific policies when relevant
- If the policy context doesn't contain the answer, say so honestly
- Keep answers concise but complete
- Use a professional but friendly tone
- If asked about something outside IT policies, politely redirect"""

    def process(self, query: str, conversation_history: str = "") -> AgentResponse:
        """Process a policy-related query"""
        try:
            # Retrieve relevant context using RAG
            context = self.rag_manager.get_context(query, n_results=3)

            # Build prompt with context
            prompt = f"""CONTEXT FROM POLICY DOCUMENTS:
{context}

CONVERSATION HISTORY:
{conversation_history}

USER QUESTION:
{query}

Please answer the user's question based on the policy context provided."""

            # Generate response using Google GenAI
            response = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.system_instruction,
                    temperature=0,
                    max_output_tokens=1024,
                )
            )

            return AgentResponse(
                agent_name=self.name,
                success=True,
                message=response.text,
                data={
                    "context_used": context[:200] + "..." if len(context) > 200 else context
                }
            )

        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                success=False,
                message="I encountered an error while looking up policy information.",
                error=str(e)
            )
