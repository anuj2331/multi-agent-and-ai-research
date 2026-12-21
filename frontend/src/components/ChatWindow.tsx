import { FormEvent, useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  CircleAlert,
  BookOpenText,
  Check,
  CircleDashed,
  ExternalLink,
  FileText,
  Globe2,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  ApiError,
  getThread,
  sendChat,
  sendGeneralChat,
  type ChatMessage,
} from "../services/api";
import { GENERAL_THREAD_STORAGE_KEY, THREAD_STORAGE_KEY } from "../constants";
import MessageBubble from "./MessageBubble";

const suggestions = [
  "What should I consider before making this decision?",
  "Compare the options in my research notes",
  "Summarize the strongest evidence and open questions",
];

const generalSuggestions = [
  "Explain a concept I am trying to understand",
  "Help me brainstorm ideas for a project",
  "Give me a simple step-by-step plan",
];

type Props = {
  mode: "research" | "general";
  threadId: string;
  initialResearch?: { question: string; enableWebSearch: boolean };
  onInitialResearchConsumed: () => void;
};

export default function ChatWindow({
  mode,
  threadId,
  initialResearch,
  onInitialResearchConsumed,
}: Props) {
  const storageKey = mode === "general" ? GENERAL_THREAD_STORAGE_KEY : THREAD_STORAGE_KEY;
  const isGeneral = mode === "general";
  const activeSuggestions = isGeneral ? generalSuggestions : suggestions;
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [enableWebSearch, setEnableWebSearch] = useState(initialResearch?.enableWebSearch ?? false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [loadingThread, setLoadingThread] = useState(true);
  const bottomRef = useRef<HTMLDivElement>(null);
  const initialResearchStarted = useRef(false);
  const latestAssistant = [...messages].reverse().find((message) => message.role === "assistant");
  const traceByAgent = new Map(
    (latestAssistant?.trace ?? []).map((step) => [step.agent.toLowerCase(), step]),
  );
  const workflow = [
    { key: "supervisor", name: "Supervisor Agent", detail: "Planning tasks and assigning agents", icon: Sparkles },
    { key: "researcher", name: "Research Agent", detail: "Searching sources and specifications", icon: Search },
    { key: "analyst", name: "Analysis Agent", detail: "Comparing evidence and benchmarks", icon: Globe2 },
    { key: "knowledge", name: "Knowledge Agent", detail: "Retrieving relevant documents", icon: BookOpenText },
    { key: "verifier", name: "Verification Agent", detail: "Checking claims against sources", icon: ShieldCheck },
  ];

  useEffect(() => {
    let active = true;
    let loadingTimeout: number | undefined;
    setMessages([]);
    setError("");
    setLoadingThread(true);
    if (localStorage.getItem(storageKey) !== threadId) {
      setLoadingThread(false);
      return () => {
        active = false;
      };
    }

    loadingTimeout = window.setTimeout(() => {
      if (active) {
        setLoadingThread(false);
        setError(
          "Conversation loading is taking longer than expected. The backend may be starting; you can still send a new message.",
        );
      }
    }, 12_000);

    getThread(threadId)
      .then((thread) => {
        if (active) {
          window.clearTimeout(loadingTimeout);
          setMessages(thread.messages);
          setLoadingThread(false);
        }
      })
      .catch((requestError: unknown) => {
        if (!active) return;
        window.clearTimeout(loadingTimeout);
        if (requestError instanceof ApiError && requestError.status === 404) {
          if (localStorage.getItem(storageKey) === threadId) {
            localStorage.removeItem(storageKey);
          }
        } else {
          setError(
            requestError instanceof Error
              ? requestError.message
              : "Could not load this conversation.",
          );
        }
        setLoadingThread(false);
      });
    return () => {
      active = false;
      window.clearTimeout(loadingTimeout);
    };
  }, [storageKey, threadId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  useEffect(() => {
    if (!loadingThread && initialResearch && !initialResearchStarted.current) {
      initialResearchStarted.current = true;
      onInitialResearchConsumed();
      void submit(undefined, initialResearch.question);
    }
  }, [loadingThread, initialResearch, onInitialResearchConsumed]);

  async function submit(event?: FormEvent, suggested?: string) {
    event?.preventDefault();
    const text = (suggested ?? question).trim();
    if (!text || busy) return;

    setQuestion("");
    setError("");
    setMessages((current) => [...current, { role: "user", content: text }]);
    setBusy(true);
    try {
      const result = isGeneral
        ? await sendGeneralChat(text, threadId)
        : await sendChat(text, threadId, enableWebSearch);
      localStorage.setItem(storageKey, threadId);
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: result.answer,
          sources: result.sources,
          trace: result.trace,
        },
      ]);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "The request failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={`research-dashboard ${isGeneral ? "general-chat-dashboard" : ""}`}>
      <div className="conversation-panel">
        <section className={`conversation ${messages.length ? "has-messages" : ""}`}>
          {loadingThread ? (
            <div className="thread-loading">Loading your conversation...</div>
          ) : messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-kicker"><span className="kicker-line" /> YOUR THINKING PARTNER</div>
              <h1>{isGeneral ? <>Ask freely.<br />Explore <span>any idea.</span></> : <>Good research starts<br />with a <span>better question.</span></>}</h1>
              <p className="welcome-description">
                {isGeneral
                  ? "Ask a question to search the web and get an answer with supporting links. Local documents are not used."
                  : <>Explore your ideas, weigh the evidence, and make<br className="desktop-break" /> decisions with confidence.</>}
              </p>
              <div className="suggestion-grid">
                {activeSuggestions.map((suggestion, index) => (
                  <button className="suggestion-card" key={suggestion} onClick={() => void submit(undefined, suggestion)}>
                    <span className={`suggestion-icon tone-${index}`}><Sparkles size={15} /></span>
                    <span>{suggestion}</span>
                    <span className="suggestion-arrow">↗</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message, index) => (
                <MessageBubble
                  key={`${index}-${message.role}`}
                  message={message}
                  showResearchDetails={isGeneral}
                  assistantLabel={isGeneral ? "General assistant" : "Research assistant"}
                />
              ))}
              {busy && (
                <article className="message assistant">
                  <div className="message-avatar assistant"><Sparkles size={15} /></div>
                  <div className="message-body">
                    <div className="message-author">{isGeneral ? "General assistant" : "Research assistant"}</div>
                    <div className="thinking"><span /><span /><span />{isGeneral ? " Thinking" : " Researching and verifying"}</div>
                  </div>
                </article>
              )}
              {error && <div className="error-banner" role="alert">{error}</div>}
              <div ref={bottomRef} />
            </div>
          )}
        </section>

      <div className="composer-wrap">
        <form className="composer" onSubmit={(event) => void submit(event)}>
          <textarea
            aria-label={isGeneral ? "Ask a general question" : "Ask a research question"}
            placeholder={isGeneral ? "Ask a general question..." : "Ask anything, or share a decision you're working through..."}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if (event.nativeEvent.isComposing) return;
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                void submit();
              }
            }}
            rows={2}
          />
          <div className="composer-footer">
            {isGeneral ? (
              <span className="web-search-toggle">Web search on · links included</span>
            ) : (
              <label className="web-search-toggle">
                <input
                  type="checkbox"
                  checked={enableWebSearch}
                  onChange={(event) => setEnableWebSearch(event.target.checked)}
                />
                <span>Include web research</span>
              </label>
            )}
            <div className="composer-controls">
              <span className="enter-hint">↵ to send</span>
              <button className="send-button" type="submit" disabled={!question.trim() || busy} aria-label="Send question">
                <ArrowUp size={17} />
              </button>
            </div>
          </div>
        </form>
        {error && messages.length === 0 && <div className="error-banner composer-error" role="alert">{error}</div>}
        <p className="disclaimer">
          {isGeneral
            ? "Web results are retrieved for each question. Check the linked sources for details."
            : "AI can make mistakes. Verify important information with reliable sources."}
        </p>
      </div>
      </div>
      {!isGeneral && <aside className="research-insights">
        <section className="insight-card workflow-card">
          <div className="insight-heading">
            <div><Sparkles size={15} /><h2>Agent Workflow</h2></div>
            <span className={`live-badge ${busy ? "working" : ""}`}><span />{busy ? "Working" : latestAssistant ? "Complete" : "Ready"}</span>
          </div>
          <ol className="workflow-list">
            {workflow.map((agent) => {
              const step = traceByAgent.get(agent.key);
              const failed = step?.status === "failed";
              const Icon = agent.icon;
              return (
                <li className="workflow-step" key={agent.key}>
                  <span className={`workflow-icon ${failed ? "failed" : step ? "complete" : ""}`}><Icon size={15} /></span>
                  <span className="workflow-copy">
                    <strong>{agent.name}</strong>
                    <span>{step?.summary ?? agent.detail}</span>
                  </span>
                  <span className={`workflow-status ${failed ? "failed" : step ? "complete" : busy ? "pending" : ""}`}>
                    {failed ? <CircleAlert size={12} /> : step ? <Check size={12} /> : <CircleDashed size={12} />}
                  </span>
                </li>
              );
            })}
          </ol>
        </section>

        <section className="insight-card reference-card">
          <div className="insight-heading">
            <div><BookOpenText size={15} /><h2>Sources &amp; References</h2></div>
            <span className="reference-count">{latestAssistant?.sources?.length ?? 0}</span>
          </div>
          {latestAssistant?.sources?.length ? (
            <ol className="reference-list">
              {latestAssistant.sources.slice(0, 6).map((source, index) => (
                <li key={`${source.source}-${index}`}>
                  <span className="reference-number">{index + 1}</span>
                  <span className="reference-copy">
                    <strong>{source.source}</strong>
                    <small>{source.kind === "web" ? "Web research" : "Knowledge base"}</small>
                  </span>
                  {source.url && (
                    <a href={source.url} target="_blank" rel="noreferrer" aria-label={`Open ${source.source}`}>
                      <ExternalLink size={12} />
                    </a>
                  )}
                </li>
              ))}
            </ol>
          ) : (
            <div className="insight-empty">
              <FileText size={16} />
              <span>Sources used for your latest answer will appear here.</span>
            </div>
          )}
        </section>
      </aside>}
    </div>
  );
}
