import streamlit as st
from app import ITSupportSystem
import uuid

# Page configuration
st.set_page_config(
    page_title="IT Support System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stApp {
        max-width: 1200px;
        margin: 0 auto;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        display: flex;
        flex-direction: column;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .assistant-message {
        background-color: #f5f5f5;
        border-left: 4px solid #4caf50;
    }
    .message-role {
        font-weight: bold;
        margin-bottom: 0.5rem;
        color: #333;
    }
    .message-content {
        color: #555;
        line-height: 1.6;
    }
    .sidebar-info {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
        margin-bottom: 1rem;
    }
    .agent-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 1rem;
        font-size: 0.875rem;
        font-weight: 600;
        margin-right: 0.5rem;
    }
    .badge-policy {
        background-color: #e3f2fd;
        color: #1976d2;
    }
    .badge-user {
        background-color: #f3e5f5;
        color: #7b1fa2;
    }
    .badge-ticket {
        background-color: #fff3e0;
        color: #e65100;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def initialize_system():
    """Initialize the IT Support System (cached)"""
    return ITSupportSystem()


def get_session_id():
    """Get or create session ID"""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    return st.session_state.session_id


def initialize_chat_history():
    """Initialize chat history in session state"""
    if "messages" not in st.session_state:
        st.session_state.messages = []


def display_message(role: str, content: str):
    """Display a chat message"""
    css_class = "user-message" if role == "user" else "assistant-message"
    role_display = "You" if role == "user" else "Assistant"
    icon = "👤" if role == "user" else "🤖"

    st.markdown(f"""
    <div class="chat-message {css_class}">
        <div class="message-role">{icon} {role_display}</div>
        <div class="message-content">{content}</div>
    </div>
    """, unsafe_allow_html=True)


def main():
    # Header
    st.title("🤖 IT Support Multi-Agent System")
    st.markdown("Powered by LangGraph, Groq LLaMA 3.3, and Redis")
    st.markdown("---")

    # Initialize system
    try:
        with st.spinner("Initializing system..."):
            system = initialize_system()
        session_id = get_session_id()
        initialize_chat_history()
    except Exception as e:
        st.error(f"❌ Failed to initialize system: {e}")
        st.info(
            "Please check your .env file and ensure GROQ_API_KEY and REDIS_PASSWORD are set.")
        st.stop()

    # Sidebar
    with st.sidebar:
        st.header("ℹ️ System Information")

        st.markdown("""
        <div class="sidebar-info">
            <strong>Available Agents:</strong><br>
            <span class="agent-badge badge-policy">📚 Policy Expert</span><br>
            <span class="agent-badge badge-user">👥 User Manager</span><br>
            <span class="agent-badge badge-ticket">🎫 Ticket Master</span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("### What can I help you with?")
        st.markdown("""
        **Policy Questions:**
        - VPN password policy
        - Hardware allocation
        - Remote work policies
        
        **User Management:**
        - Add/update/delete users
        - List all users
        - Search for users
        
        **Ticket Creation:**
        - Report bugs or issues
        - Create support tickets
        - View ticket history
        """)

        st.markdown("---")

        # Session management
        st.markdown("### Session Management")
        col1, col2 = st.columns(2)

        with col1:
            if st.button("🗑️ Clear Chat", use_container_width=True):
                st.session_state.messages = []
                system.clear_session(session_id)
                st.rerun()

        with col2:
            if st.button("📜 History", use_container_width=True):
                history = system.get_conversation_history(session_id, limit=20)
                if history:
                    st.session_state.show_history = True
                else:
                    st.info("No conversation history")

        st.markdown(f"**Session ID:** `{session_id[:8]}...`")

        # Example queries
        st.markdown("---")
        st.markdown("### 💡 Example Queries")

        examples = [
            "What's the VPN password policy?",
            "Add user Alice (alice@company.com) as Developer",
            "List all users in the database",
            "Create a ticket: Dashboard is broken",
            "What are the remote work policies?"
        ]

        for example in examples:
            if st.button(f"📝 {example}", key=example, use_container_width=True):
                st.session_state.messages.append(
                    {"role": "user", "content": example})
                with st.spinner("Processing..."):
                    response = system.process_message(example, session_id)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": response})
                st.rerun()

    # Main chat interface
    chat_container = st.container()

    with chat_container:
        # Display chat history
        for message in st.session_state.messages:
            display_message(message["role"], message["content"])

        # Show history modal if requested
        if st.session_state.get("show_history", False):
            with st.expander("📜 Full Conversation History", expanded=True):
                history = system.get_conversation_history(session_id, limit=50)
                for msg in history:
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    timestamp = msg.get("timestamp", "")
                    st.markdown(f"**{role.upper()}** ({timestamp}):")
                    st.markdown(content)
                    st.markdown("---")

                if st.button("Close History"):
                    st.session_state.show_history = False
                    st.rerun()

    # Chat input
    st.markdown("---")

    # Use columns for better layout
    col1, col2 = st.columns([6, 1])

    with col1:
        user_input = st.chat_input(
            "Type your message here...", key="chat_input")

    # Process user input
    if user_input:
        # Add user message to chat
        st.session_state.messages.append(
            {"role": "user", "content": user_input})

        # Get response from system
        with st.spinner("🤔 Processing your request..."):
            try:
                response = system.process_message(user_input, session_id)
                st.session_state.messages.append(
                    {"role": "assistant", "content": response})
            except Exception as e:
                error_message = f"❌ Error: {str(e)}"
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_message})

        # Rerun to display new messages
        st.rerun()

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; font-size: 0.875rem;">
        Built with LangGraph • Groq • ChromaDB • Redis • Streamlit
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
