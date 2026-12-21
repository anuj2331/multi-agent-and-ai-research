import { AlertTriangle, Check, CircleDashed, Sparkles } from "lucide-react";
import type { AgentStep } from "../services/api";

export default function AgentTrace({ steps }: { steps: AgentStep[] }) {
  if (!steps.length) return null;

  return (
    <details className="agent-trace">
      <summary>
        <Sparkles size={14} />
        <span>Agent activity</span>
        <span className="trace-count">{steps.length} agents</span>
      </summary>
      <ol>
        {steps.map((step, index) => (
          <li className={step.status === "failed" ? "trace-failed" : ""} key={`${step.agent}-${index}`}>
            <span className={`trace-icon ${step.status === "failed" ? "failed" : ""}`}>
              {step.status === "complete" ? <Check size={12} /> : step.status === "failed" ? <AlertTriangle size={12} /> : <CircleDashed size={12} />}
            </span>
            <span className="trace-copy">
              <strong>{step.agent}</strong>
              <span>{step.summary}</span>
            </span>
          </li>
        ))}
      </ol>
    </details>
  );
}
