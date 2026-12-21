import { FormEvent, useState } from "react";
import { ArrowRight, BookOpenText, Globe2, Search, Sparkles } from "lucide-react";

export default function ResearchSetup({
  onStartResearch,
}: {
  onStartResearch: (question: string, enableWebSearch: boolean) => void;
}) {
  const [question, setQuestion] = useState("");
  const [enableWebSearch, setEnableWebSearch] = useState(false);
  const [error, setError] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    const researchQuestion = question.trim();
    if (!researchQuestion) {
      setError("Enter a research question to continue.");
      return;
    }
    onStartResearch(researchQuestion, enableWebSearch);
  }

  return (
    <section className="research-setup-page">
      <div className="research-setup-card">
        <span className="welcome-kicker"><span className="kicker-line" /> START A NEW PROJECT</span>
        <div className="setup-title">
          <span className="setup-icon"><Search size={20} /></span>
          <div>
            <h1>What would you like to research?</h1>
            <p>Set a clear question. Your agents will gather evidence, analyze options, and verify the result.</p>
          </div>
        </div>

        <form onSubmit={submit}>
          <label className="setup-label" htmlFor="research-question">Research question</label>
          <textarea
            id="research-question"
            className="research-question"
            value={question}
            onChange={(event) => {
              setQuestion(event.target.value);
              if (error) setError("");
            }}
            placeholder="For example: Compare three project management tools for a small research team."
            rows={5}
            maxLength={4000}
            autoFocus
          />
          <div className="setup-field-note">{question.length}/4000 characters</div>

          <div className="research-sources">
            <div className="research-source-copy">
              <span className="source-option-icon"><Globe2 size={17} /></span>
              <span><strong>Include web research</strong><small>Let the research agent search the web for supporting sources.</small></span>
            </div>
            <label className="switch-control" aria-label="Include web research">
              <input
                type="checkbox"
                checked={enableWebSearch}
                onChange={(event) => setEnableWebSearch(event.target.checked)}
              />
              <span />
            </label>
          </div>
          <div className="setup-source-note">
            <BookOpenText size={14} />
            <span>Your shared knowledge base is used automatically. Use Knowledge Base in the sidebar to manage documents.</span>
          </div>

          {error && <p className="setup-error" role="alert">{error}</p>}
          <div className="setup-footer">
            <span><Sparkles size={14} /> Five agents will collaborate on your question.</span>
            <button type="submit" className="start-research-button">
              Start research <ArrowRight size={15} />
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
