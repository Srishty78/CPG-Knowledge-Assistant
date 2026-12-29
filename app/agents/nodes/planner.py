import logfire

from app.agents.state import AgentState
from app.gateway import get_langchain_llm

# LLM client (OpenAI-compatible); swap providers via .env
llm = get_langchain_llm(feature="planner")

def planner_node(state: AgentState):
    """
    The Planner determines if a search is needed based on the ENTIRE conversation.
    """
    # Get the conversation history (excluding the latest message)
    history = ""
    for msg in state["messages"][:-1]:
        role = "User" if msg["role"] == "user" else "Assistant"
        history += f"{role}: {msg['content']}\n"
    
    user_message = state["messages"][-1]["content"] if state["messages"] else ""
    
    prompt = f"""
    You are an intelligent Assistant Planner for a Consumer Packaged Goods (CPG) knowledge assistant.
    Analyze the conversation history and the latest user message.

    CONVERSATION HISTORY:
    {history}

    LATEST MESSAGE:
    "{user_message}"

    Task:
    1. If the latest message is a greeting (hi, hello) or a question that can be answered using ONLY the conversation history above (e.g., "what did I just ask"), respond with 'CONVERSATIONAL'.
    2. If it is a question about CPG operations (demand forecasting, inventory, supply chain, logistics, cold chain, quality and food safety, packaging and sustainability, trade promotions, pricing, SKU lifecycle, NPI, manufacturing/OEE, or retail execution) that requires documentation, output a refined search query.

    Output ONLY 'CONVERSATIONAL' or the search query.
    """

    with logfire.span("🧠 Planner Decision"):
        try:
            decision = llm.invoke(prompt).content.strip()
        except Exception as e:  # noqa: BLE001
            logfire.error(f"Planner LLM failed: {e}")
            decision = user_message
        logfire.info(f"Intent identified: {decision}")

    domain_keywords = (
        "cpg", "demand", "forecast", "inventory", "replenish", "safety stock",
        "reorder", "supply chain", "logistic", "freight", "cold chain", "otif",
        "warehouse", "3pl", "quality", "food safety", "haccp", "fsm", "recall",
        "shelf life", "allergen", "packaging", "sustainab", "recycl", "epr",
        "promotion", "tpr", "pricing", "trade spend", "elasticity", "sku",
        "assortment", "npi", "cannibal", "manufactur", "oee", "capacity",
        "retail", "planogram", "merchandis", "shrink", "fe fo", "fefo",
        "how do", "what is", "explain", "target", "policy",
    )
    is_greeting = user_message.strip().lower() in {
        "hi", "hello", "hey", "thanks", "thank you", "bye", "good morning",
    }
    if decision == "CONVERSATIONAL" and not is_greeting and not history:
        decision = user_message

    if decision == "CONVERSATIONAL" and any(
        kw in user_message.lower() for kw in domain_keywords
    ):
        decision = user_message

    if decision == "CONVERSATIONAL":
        return {
            "current_query": "CONVERSATIONAL",
            "status": "Handling conversationally (using memory)...",
            "plan": ["Intent: Conversational/Memory", "Retrieval: Skipped"]
        }
    
    return {
        "current_query": decision,
        "status": f"Technical research needed. Searching for: {decision}",
        "plan": ["Intent: Technical", f"Search Term: {decision}"]
    }
