from typing import Dict, Any, Optional
from agents.router_agent import RouterAgent
from agents.policy_agent import PolicyAgent
from agents.user_manager_agent import UserManagerAgent
from agents.ticket_agent import TicketAgent
from tools.memory_manager import MemoryManager
from model.models import AgentResponse


class Orchestrator:
    """Google Agent SDK-based orchestrator for multi-agent system"""

    def __init__(
        self,
        router: RouterAgent,
        policy_agent: PolicyAgent,
        user_manager: UserManagerAgent,
        ticket_agent: TicketAgent,
        memory_manager: MemoryManager
    ):
        self.router = router
        self.policy_agent = policy_agent
        self.user_manager = user_manager
        self.ticket_agent = ticket_agent
        self.memory_manager = memory_manager

    def process_query(self, query: str, session_id: str) -> str:
        """Process a user query through the orchestrator"""
        try:
            # Get conversation history
            conversation_history = self.memory_manager.get_context_for_llm(
                session_id)

            # Step 1: Route the query
            routing_decision = self.router.route(query, conversation_history)
            selected_agent = routing_decision.selected_agent

            print(
                f"[Orchestrator] Routing to: {selected_agent} (confidence: {routing_decision.confidence})")
            print(f"[Orchestrator] Reasoning: {routing_decision.reasoning}")

            # Step 2: Execute the selected agent
            agent_response: AgentResponse = None

            if selected_agent == "policy_expert":
                agent_response = self.policy_agent.process(
                    query, conversation_history)
            elif selected_agent == "user_manager":
                agent_response = self.user_manager.process(
                    query, conversation_history)
            elif selected_agent == "ticket_master":
                agent_response = self.ticket_agent.process(
                    query, conversation_history)
            elif selected_agent == "general":
                response_text = self.router.handle_general(
                    query, conversation_history)
                agent_response = AgentResponse(
                    agent_name="General Assistant",
                    success=True,
                    message=response_text
                )
            else:
                agent_response = AgentResponse(
                    agent_name="Unknown",
                    success=False,
                    message="Unable to route your query. Please try rephrasing.",
                    error="Unknown agent selected"
                )

            # Step 3: Save to memory
            self.memory_manager.add_message(session_id, "user", query)
            self.memory_manager.add_message(
                session_id, "assistant", agent_response.message)

            return agent_response.message

        except Exception as e:
            error_message = f"I encountered an error while processing your request: {str(e)}"
            print(f"[Orchestrator Error] {e}")
            return error_message
