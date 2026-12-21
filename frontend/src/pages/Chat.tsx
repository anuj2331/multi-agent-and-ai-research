import ChatWindow from "../components/ChatWindow";

export default function Chat({
  mode,
  threadId,
  initialResearch,
  onInitialResearchConsumed,
}: {
  mode: "research" | "general";
  threadId: string;
  initialResearch?: { question: string; enableWebSearch: boolean };
  onInitialResearchConsumed: () => void;
}) {
  return (
    <ChatWindow
      mode={mode}
      threadId={threadId}
      initialResearch={initialResearch}
      onInitialResearchConsumed={onInitialResearchConsumed}
    />
  );
}
