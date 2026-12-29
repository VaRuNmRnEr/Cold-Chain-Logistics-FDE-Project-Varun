import os
import sys
import uuid
from pathlib import Path
from dotenv import load_dotenv
from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

# ==========================================
# 1. SETUP & PATH RESOLUTION
# ==========================================
script_dir = Path(__file__).resolve().parent
project_root = script_dir.parents[0]

if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.agent_tools import query_telemetry_db, fetch_corridor_conditions, search_compliance_sop

load_dotenv(project_root / ".env")

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# ==========================================
# 2. FACTORY INITIALIZATION: AGENT REASONER LLM
# ==========================================

AGENT_LLM_SETTING = os.getenv("Agent_llm", "OLLAMA").strip().upper()

if AGENT_LLM_SETTING == "OPENAI":
    print("🤖 Brain Mode: Utilizing Cloud OpenAI Reasoner (gpt-4o)...")
    from langchain_openai import ChatOpenAI
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

elif AGENT_LLM_SETTING == "GEMINI":
    print("✨ Brain Mode: Utilizing Google Gemini Cloud Reasoner...")
    from langchain_google_genai import ChatGoogleGenerativeAI
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",   # Fast & generous free tier. Or use "gemini-2.5-pro" for heavier reasoning
        temperature=0,
        google_api_key=os.getenv("GEMINI_API_KEY"),
        max_output_tokens=2048,
    )

else:  # FALLBACK / DEFAULT RUNNER MODE
    print("🤗 Brain Mode: Local Fallback Activated. Binding Local Ollama (qwen2.5:7b)...")
    from langchain_community.chat_models import ChatOllama
    llm = ChatOllama(model="qwen2.5:7b", temperature=0, num_predict=1024)

fde_tools = [query_telemetry_db, fetch_corridor_conditions, search_compliance_sop]
llm_with_tools = llm.bind_tools(fde_tools)

# Load the business instructions once so every reasoner invocation receives them.
prompt_path = project_root / "src" / "prompts" / "system_prompt.txt"
try:
    system_instructions = prompt_path.read_text(encoding="utf-8")
except FileNotFoundError:
    print(f"Error: Could not find {prompt_path}")
    system_instructions = "You are a helpful AI assistant."

system_prompt = SystemMessage(content=system_instructions)


# ==========================================
# 3. GRAPH ARCHITECTURE ASSEMBLY
# ==========================================
def reasoning_node(state: AgentState):
    response = llm_with_tools.invoke([system_prompt, *state["messages"]])
    return {"messages": [response]}

print("⚙️ Compiling LangGraph FDE Orchestrator...")
graph_builder = StateGraph(AgentState)
graph_builder.add_node("reasoner", reasoning_node)
graph_builder.add_node("tools", ToolNode(fde_tools))

graph_builder.add_edge(START, "reasoner")
graph_builder.add_conditional_edges("reasoner", tools_condition)
graph_builder.add_edge("tools", "reasoner")

fde_agent = graph_builder.compile(checkpointer=MemorySaver())


# ==========================================
# 4. CHAT LOOP TESTING PANEL
# ==========================================
if __name__ == "__main__":
    print("\n" + "="*55)
    print("🚀 FDE Supply Chain Orchestrator State Machine Online")
    print(f"   Configured Execution: [LLM: {AGENT_LLM_SETTING}] -> [Embeddings: {os.getenv('Embeddings_model', 'LOCAL')}]")
    print("="*55 + "\n")

    thread_config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    while True:
        try:
            user_input = input("\nDispatcher > ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break

        try:
            events = fde_agent.stream(
                {"messages": [("user", user_input)]},
                config=thread_config,
                stream_mode="updates",
            )
            for event in events:
                for node_name, node_state in event.items():
                    if node_name == "tools":
                        print("   [System] 🔄 Retrieving external data elements via ToolNode...")
                    elif node_name == "reasoner":
                        latest_msg = node_state["messages"][-1]
                        if latest_msg.content:
                            if isinstance(latest_msg.content, list):
                                text_output = "\n".join(
                                    block.get("text", "")
                                    for block in latest_msg.content
                                    if isinstance(block, dict) and block.get("type") == "text"
                                )
                            else:
                                text_output = latest_msg.content

                            if text_output.strip():
                                print(f"\n🤖 FDE Agent:\n{text_output}")
        except Exception as exc:
            print(f"\n❌ FDE Agent Error: {exc}")
