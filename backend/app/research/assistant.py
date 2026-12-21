from langchain_chroma import Chroma
from langchain_core.runnables import Runnable
from langgraph.graph import END, START, StateGraph

from app.agents.analyst import run_analyst
from app.agents.knowledge import run_knowledge_agent
from app.agents.researcher import run_researcher
from app.agents.supervisor import run_supervisor
from app.agents.verifier import run_verifier
from app.config import Settings
from app.research.state import ResearchState


class ResearchAssistant:
    def __init__(
        self,
        model: Runnable,
        vector_store: Chroma,
        settings: Settings,
    ) -> None:
        self.model = model
        self.vector_store = vector_store
        self.settings = settings
        self.graph = self._build_graph()

    async def _supervisor(self, state: ResearchState) -> dict:
        return await run_supervisor(state, self.model)

    async def _knowledge(self, state: ResearchState) -> dict:
        return await run_knowledge_agent(state, self.vector_store)

    async def _researcher(self, state: ResearchState) -> dict:
        return await run_researcher(state, self.settings)

    async def _analyst(self, state: ResearchState) -> dict:
        return await run_analyst(state, self.model)

    async def _verifier(self, state: ResearchState) -> dict:
        verification = await run_verifier(state, self.model)
        verification["messages"] = [
            *state.get("messages", []),
            *verification["messages"],
        ]
        return verification

    @staticmethod
    def _route_research(state: ResearchState) -> str:
        return "researcher" if state.get("enable_web_search", False) else "analyst"

    def _build_graph(self):
        graph = StateGraph(ResearchState)

        graph.add_node("supervisor", self._supervisor)
        graph.add_node("knowledge", self._knowledge)
        graph.add_node("researcher", self._researcher)
        graph.add_node("analyst", self._analyst)
        graph.add_node("verifier", self._verifier)

        graph.add_edge(START, "supervisor")
        graph.add_edge("supervisor", "knowledge")
        graph.add_conditional_edges(
            "knowledge",
            self._route_research,
            {
                "researcher": "researcher",
                "analyst": "analyst",
            },
        )
        graph.add_edge("researcher", "analyst")
        graph.add_edge("analyst", "verifier")
        graph.add_edge("verifier", END)
        return graph.compile()

    async def ainvoke(self, initial_state: ResearchState) -> ResearchState:
        return await self.graph.ainvoke(initial_state)
