import { useEffect, useState } from "react";
import {
  BookOpenText,
  Check,
  CircleDashed,
  FileText,
  Globe2,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { ApiError, getThread, type AgentStep, type ChatMessage, type Source } from "../services/api";

const agents = [
  { key: "supervisor", name: "Supervisor Agent", description: "Turns your question into a focused research plan.", icon: Sparkles },
  { key: "knowledge", name: "Knowledge Agent", description: "Retrieves useful evidence from the shared knowledge base.", icon: BookOpenText },
  { key: "researcher", name: "Research Agent", description: "Finds web sources when web research is enabled.", icon: Search },
  { key: "analyst", name: "Analyst Agent", description: "Synthesizes findings and explains important trade-offs.", icon: Globe2 },
  { key: "verifier", name: "Verifier Agent", description: "Checks the answer against the available evidence.", icon: ShieldCheck },
];

export default function WorkflowDashboard({ threadId }: {
  threadId: string;
}) {
  const [latestAnswer, setLatestAnswer] = useState<ChatMessage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    setLatestAnswer(null);
    getThread(threadId)
      .then((thread) => {
        if (!active) return;
        const answer = [...thread.messages].reverse().find((message) => message.role === "assistant") ?? null;
        setLatestAnswer(answer);
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        if (!(requestError instanceof ApiError && requestError.status === 404)) {
          setError(requestError instanceof Error ? requestError.message : "Could not load workflow details.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [threadId]);

  const traceByAgent = new Map(
    (latestAnswer?.trace ?? []).map((step) => [step.agent.toLowerCase(), step]),
  );
  const sources: Source[] = latestAnswer?.sources ?? [];

  return (
    <section className="workflow-dashboard-page">
      <div className="workflow-dashboard-heading">
        <div>
          <span className="welcome-kicker"><span className="kicker-line" /> RESEARCH ORCHESTRATION</span>
          <h1>Multi-agent <span>workflow</span></h1>
          <p>Each agent contributes a distinct step to your research. Results shown here are from this conversation.</p>
        </div>
      </div>

      {error && <p className="setup-error" role="alert">{error}</p>}

      <div className="workflow-dashboard-grid">
        <section className="workflow-overview-card">
          <div className="workflow-dashboard-card-heading">
            <div><Sparkles size={16} /><h2>Agent workflow</h2></div>
            <span className="workflow-run-state">
              <span className={`connection-dot ${latestAnswer ? "workflow-done" : ""}`} />
              {loading ? "Loading" : latestAnswer ? "Latest run complete" : "Ready to start"}
            </span>
          </div>
          <ol className="workflow-detail-list">
            {agents.map((agent, index) => {
              const step: AgentStep | undefined = traceByAgent.get(agent.key);
              const Icon = agent.icon;
              return (
                <li className="workflow-detail-step" key={agent.key}>
                  <span className={`workflow-detail-icon ${step ? "complete" : ""}`}><Icon size={17} /></span>
                  <span className="workflow-detail-copy">
                    <strong>{agent.name}</strong>
                    <span>{step?.summary ?? agent.description}</span>
                  </span>
                  <span className={`workflow-detail-status ${step ? "complete" : ""}`}>
                    {step ? <Check size={14} /> : <CircleDashed size={14} />}
                  </span>
                  {index < agents.length - 1 && <span className="workflow-connector" />}
                </li>
              );
            })}
          </ol>
          {!loading && !latestAnswer && (
            <div className="workflow-empty">
              <p>No research run in this conversation yet. Start a research project to see each agent’s results here.</p>
            </div>
          )}
        </section>

        <aside className="workflow-side-column">
          <section className="workflow-overview-card latest-answer-card">
            <div className="workflow-dashboard-card-heading">
              <div><FileText size={16} /><h2>Latest research</h2></div>
            </div>
            {loading ? (
              <p className="workflow-placeholder">Loading the latest conversation…</p>
            ) : latestAnswer ? (
              <div className="latest-answer-content">
                <p>{latestAnswer.content}</p>
                <span>{sources.length} source{sources.length === 1 ? "" : "s"} used</span>
              </div>
            ) : (
              <p className="workflow-placeholder">The most recent research answer will appear here after your first run.</p>
            )}
          </section>
          <section className="workflow-overview-card workflow-sources-card">
            <div className="workflow-dashboard-card-heading">
              <div><BookOpenText size={16} /><h2>Evidence used</h2></div>
              <span className="reference-count">{sources.length}</span>
            </div>
            {sources.length ? (
              <ol className="reference-list">
                {sources.slice(0, 6).map((source, index) => (
                  <li key={`${source.source}-${index}`}>
                    <span className="reference-number">{index + 1}</span>
                    <span className="reference-copy">
                      <strong>{source.source}</strong>
                      <small>{source.kind === "web" ? "Web research" : "Knowledge base"}</small>
                    </span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="workflow-placeholder">Sources from the latest run will appear here.</p>
            )}
          </section>
        </aside>
      </div>
    </section>
  );
}
