"""One class per Stage 3 step — import registry from here."""

from backend.steps.step1_chat import ChatStep
from backend.steps.step2_rag import RagStep
from backend.steps.step3_agent import AgentStep
from backend.steps.step4_support import SupportStep
from backend.steps.step5_mcp import McpStep

ALL_STEPS = [
    ChatStep(),
    RagStep(),
    AgentStep(),
    SupportStep(),
    McpStep(),
]
