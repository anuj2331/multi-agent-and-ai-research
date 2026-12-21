import { ChangeEvent, FormEvent, useEffect, useRef, useState } from "react";
import { FileText, LoaderCircle, Plus, Trash2, Upload } from "lucide-react";
import {
  addText,
  getDocuments,
  removeDocument,
  uploadDocument,
  type DocumentRecord,
} from "../services/api";

export default function Documents() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [text, setText] = useState("");
  const [source, setSource] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);

  async function refresh() {
    setLoading(true);
    try {
      setDocuments(await getDocuments());
      setError("");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not load documents.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function onAddText(event: FormEvent) {
    event.preventDefault();
    if (!text.trim() || busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await addText(text, source.trim() || "Pasted text");
      setNotice(`Added ${result.chunks_added} text chunks.`);
      setText("");
      setSource("");
      await refresh();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not add these notes.");
    } finally {
      setBusy(false);
    }
  }

  async function onFileSelected(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await uploadDocument(file);
      setNotice(`Added "${result.source}" (${result.chunks_added} text chunks).`);
      await refresh();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not upload this file.");
    } finally {
      setBusy(false);
    }
  }

  async function onDelete(document: DocumentRecord) {
    const confirmed = window.confirm(`Remove "${document.source}" from the knowledge base?`);
    if (!confirmed) return;
    setError("");
    setNotice("");
    try {
      await removeDocument(document.document_id);
      setDocuments((current) => current.filter((item) => item.document_id !== document.document_id));
      setNotice(`Removed "${document.source}".`);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not remove this document.");
    }
  }

  return (
    <section className="documents-page">
      <div className="documents-heading">
        <span className="welcome-kicker"><span className="kicker-line" /> YOUR RESEARCH LIBRARY</span>
        <h1>Knowledge <span>base</span></h1>
        <p>Add notes and documents so your assistant can ground its answers in your own research.</p>
      </div>

      <div className="document-actions">
        <button className="upload-card" onClick={() => fileInput.current?.click()} disabled={busy}>
          <span className="upload-icon"><Upload size={19} /></span>
          <strong>Upload a document</strong>
          <span>Choose a PDF, Markdown, or text file · up to 10 MB</span>
          <input ref={fileInput} type="file" accept=".pdf,.md,.txt" onChange={(event) => void onFileSelected(event)} hidden />
        </button>
        <form className="notes-card" onSubmit={(event) => void onAddText(event)}>
          <div className="notes-card-title"><FileText size={16} /><strong>Paste research notes</strong></div>
          <input value={source} onChange={(event) => setSource(event.target.value)} placeholder="Source name (optional)" maxLength={500} />
          <textarea value={text} onChange={(event) => setText(event.target.value)} placeholder="Paste notes or research text..." rows={5} maxLength={200000} />
          <button type="submit" className="add-document-button" disabled={busy || !text.trim()}>
            {busy ? <><LoaderCircle size={15} className="spin" /> Adding...</> : <><Plus size={15} /> Add notes</>}
          </button>
        </form>
      </div>

      {(notice || error) && <div className={error ? "document-error" : "document-notice"} role={error ? "alert" : "status"}>{error || notice}</div>}

      <div className="documents-list-heading">
        <div><h2>Added documents</h2><span>{documents.length}</span></div>
        <p>Stored locally and searched during research.</p>
      </div>
      {loading ? (
        <div className="documents-empty"><LoaderCircle size={18} className="spin" /> Loading documents...</div>
      ) : documents.length === 0 ? (
        <div className="documents-empty"><FileText size={20} /><span>No documents yet. Add notes or upload a file to get started.</span></div>
      ) : (
        <div className="documents-list">
          {documents.map((document) => (
            <article className="document-row" key={document.document_id}>
              <span className="document-row-icon"><FileText size={16} /></span>
              <div><strong>{document.source}</strong><span>{document.chunks} searchable chunks</span></div>
              <button className="icon-button delete-document" onClick={() => void onDelete(document)} aria-label={`Remove ${document.source}`}><Trash2 size={15} /></button>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
