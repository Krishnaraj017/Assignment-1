import os
from dotenv import load_dotenv
from tools.database import DatabaseManager
from tools.memory_manager import MemoryManager
from rag_manager import RAGManager
from tools.mcp_tools import MCPJiraTools
from agents.policy_agent import PolicyAgent
from agents.user_manager_agent import UserManagerAgent
from agents.ticket_agent import TicketAgent
from agents.router_agent import RouterAgent
from agents.orchestrator import Orchestrator

# Load environment variables
load_dotenv()


class ITSupportSystem:
    """Main application class for IT Support Multi-Agent System"""

    def __init__(self):
        print("🚀 Initializing IT Support System...")

        # Validate environment variables
        self._validate_env()

        # Initialize components
        print("📊 Initializing Database...")
        self.db_manager = DatabaseManager("users.db")

        print("🧠 Initializing Memory Manager...")
        self.memory_manager = MemoryManager()

        print("📚 Initializing RAG Manager...")
        self.rag_manager = RAGManager("policy.txt")

        print("🎫 Initializing MCP Tools...")
        self.mcp_tools = MCPJiraTools()

        # Initialize agents
        print("🤖 Initializing Agents...")
        self.router = RouterAgent()
        self.policy_agent = PolicyAgent(self.rag_manager)
        self.user_manager = UserManagerAgent(self.db_manager)
        self.ticket_agent = TicketAgent(self.mcp_tools)

        # Initialize orchestrator
        print("🎭 Initializing Orchestrator...")
        self.orchestrator = Orchestrator(
            router=self.router,
            policy_agent=self.policy_agent,
            user_manager=self.user_manager,
            ticket_agent=self.ticket_agent,
            memory_manager=self.memory_manager
        )

        print("✅ IT Support System ready!\n")

    def _validate_env(self):
        """Validate required environment variables"""
        required_vars = ["GOOGLE_API_KEY", "REDIS_PASSWORD"]
        missing = [var for var in required_vars if not os.getenv(var)]

        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                f"Please create a .env file with these variables."
            )

    def process_message(self, message: str, session_id: str) -> str:
        """Process a user message"""
        return self.orchestrator.process_query(message, session_id)

    def clear_session(self, session_id: str):
        """Clear conversation history for a session"""
        self.memory_manager.clear_session(session_id)

    def get_conversation_history(self, session_id: str, limit: int = 10):
        """Get conversation history for a session"""
        return self.memory_manager.get_conversation_history(session_id, limit)


def run_cli():
    """Run the system in CLI mode"""
    system = ITSupportSystem()
    session_id = "cli_session"

    print("=" * 60)
    print("IT SUPPORT SYSTEM - CLI MODE")
    print("=" * 60)
    print("\nCommands:")
    print("  - Type your query to interact with the system")
    print("  - 'history' to view conversation history")
    print("  - 'clear' to clear conversation history")
    print("  - 'quit' to exit")
    print("\n" + "=" * 60 + "\n")

    while True:
        try:
            user_input = input("You: ").strip()

            if not user_input:
                continue

            if user_input.lower() == "quit":
                print("\n👋 Goodbye!")
                break

            if user_input.lower() == "clear":
                system.clear_session(session_id)
                print("✅ Conversation history cleared.\n")
                continue

            if user_input.lower() == "history":
                history = system.get_conversation_history(session_id)
                if history:
                    print("\n📜 Conversation History:")
                    for msg in history:
                        role = msg.get("role", "").upper()
                        content = msg.get("content", "")
                        print(f"  {role}: {content}")
                else:
                    print("No conversation history.")
                print()
                continue

            # Process message
            response = system.process_message(user_input, session_id)
            print(f"\nAssistant: {response}\n")

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    # Check if running in CLI or imported mode
    run_cli()
