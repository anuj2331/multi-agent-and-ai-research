import { useId, useState } from "react";
import { BookOpenText, ChevronDown, ExternalLink, FileText, Sparkles } from "lucide-react";
import type { ChatMessage } from "../services/api";
import AgentTrace from "./AgentTrace";

function SourceCard({
  source,
}: {
  source: NonNullable<ChatMessage["sources"]>[number];
}) {
  const [open, setOpen] = useState(false);
  const contentId = useId();

  return (
    <article className={`source-card ${open ? "open" : ""}`}>
      <div className="source-card-header">
        <button
          type="button"
          className="source-card-toggle"
          aria-expanded={open}
          aria-controls={contentId}
          onClick={() => setOpen((current) => !current)}
        >
          {source.kind === "web" ? <Sparkles size={14} /> : <FileText size={14} />}
          <strong title={source.source}>{source.source}</strong>
          <ChevronDown className="source-expand" size={14} aria-hidden="true" />
        </button>
        {source.url && (
          <a
            className="source-open-link"
            href={source.url}
            target="_blank"
            rel="noreferrer"
            aria-label={`Open ${source.source} in a new tab`}
          >
            Open source
            <ExternalLink size={12} aria-hidden="true" />
          </a>
        )}
      </div>
      {open && (
        <p className="source-card-content" id={contentId}>
          {source.content}
        </p>
      )}
    </article>
  );
}

export default function MessageBubble({
  message,
  showResearchDetails = true,
  assistantLabel = "Research assistant",
}: {
  message: ChatMessage;
  showResearchDetails?: boolean;
  assistantLabel?: string;
}) {
  const assistant = message.role === "assistant";
  return (
    <article className={`message ${message.role}`}>
      <div className={`message-avatar ${message.role}`}>
        {assistant ? <Sparkles size={15} /> : "R"}
      </div>
      <div className="message-body">
        <div className="message-author">{assistant ? assistantLabel : "You"}</div>
        <div className="message-content">{message.content}</div>
        {showResearchDetails && assistant && message.sources && message.sources.length > 0 && (
          <div className="sources">
            <div className="sources-title">
              <BookOpenText size={14} /> Evidence used <span>{message.sources.length}</span>
            </div>
            {message.sources.map((source, index) => (
              <SourceCard source={source} key={`${source.source}-${index}`} />
            ))}
          </div>
        )}
        {showResearchDetails && assistant && <AgentTrace steps={message.trace ?? []} />}
      </div>
    </article>
  );
}
