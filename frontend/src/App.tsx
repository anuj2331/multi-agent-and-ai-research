import { useEffect, useState } from "react";
import {
  Bot,
  BookOpenText,
  Facebook,
  FlaskConical,
  LogOut,
  MessageCircle,
  Plus,
  Sparkles,
  Twitter,
  Youtube,
} from "lucide-react";
import AuthPage, { type AuthMode } from "./pages/AuthPage";
import Chat from "./pages/Chat";
import Documents from "./pages/Documents";
import ResearchSetup from "./pages/ResearchSetup";
import WorkflowDashboard from "./pages/WorkflowDashboard";
import { GENERAL_THREAD_STORAGE_KEY, THREAD_STORAGE_KEY } from "./constants";
import {
  ApiError,
  checkHealth,
  getCurrentUser,
  logoutAccount,
  setAccessTokenProvider,
  type AuthSession,
  type AuthUser,
} from "./services/api";

type Page = "chat" | "documents" | "research" | "setup" | "general";
type ResearchRequest = { question: string; enableWebSearch: boolean };

function createThreadId() {
  return crypto.randomUUID();
}

function initialThreadId(storageKey: string) {
  const saved = localStorage.getItem(storageKey);
  return saved || createThreadId();
}

export default function App() {
  const [authMode, setAuthMode] = useState<AuthMode>("login");
  const [accessToken, setAccessToken] = useState(
    () => localStorage.getItem("fieldnotes-access-token"),
  );
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionError, setSessionError] = useState("");

  useEffect(() => {
    let active = true;
    if (!accessToken) {
      setAccessTokenProvider(null);
      setUser(null);
      setSessionError("");
      setIsLoading(false);
      return () => {
        active = false;
      };
    }

    localStorage.setItem("fieldnotes-access-token", accessToken);
    setAccessTokenProvider(async () => accessToken);
    setIsLoading(true);
    getCurrentUser()
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 401) {
          localStorage.removeItem("fieldnotes-access-token");
          if (active) setAccessToken(null);
        }
        if (active) {
          setUser(null);
          setSessionError(
            error instanceof Error ? error.message : "Could not verify your saved session.",
          );
        }
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    return () => {
      active = false;
    };
  }, [accessToken]);

  function onAuthenticated(session: AuthSession) {
    localStorage.setItem("fieldnotes-access-token", session.access_token);
    setUser(session.user);
    setSessionError("");
    setAccessToken(session.access_token);
  }

  async function onLogout() {
    try {
      await logoutAccount();
    } catch (error) {
      console.error("Could not revoke the server session; it will expire after seven days.", error);
    } finally {
      localStorage.removeItem("fieldnotes-access-token");
      setAccessTokenProvider(null);
      setAccessToken(null);
      setUser(null);
    }
  }

  if (isLoading) {
    return <main className="auth-shell"><p className="auth-loading">Checking your sign-in...</p></main>;
  }
  if (!user) {
    return (
      <AuthPage
        mode={authMode}
        onModeChange={setAuthMode}
        onAuthenticated={onAuthenticated}
        sessionError={sessionError}
      />
    );
  }
  return (
    <Workspace
      user={user}
      onLogout={() => void onLogout()}
    />
  );
}

function Workspace({
  user,
  onLogout,
}: {
  user: AuthUser;
  onLogout: () => void;
}) {
  const [page, setPage] = useState<Page>("chat");
  const [threadId, setThreadId] = useState(() => initialThreadId(THREAD_STORAGE_KEY));
  const [generalThreadId, setGeneralThreadId] = useState(
    () => initialThreadId(GENERAL_THREAD_STORAGE_KEY),
  );
  const [pendingResearch, setPendingResearch] = useState<ResearchRequest | null>(null);
  const [apiOnline, setApiOnline] = useState(false);
  const [configuredModel, setConfiguredModel] = useState("Loading...");
  const userLabel = user.username || user.email;

  useEffect(() => {
    let active = true;
    const checkApi = () => {
      checkHealth()
        .then((health) => {
          if (active) {
            setApiOnline(true);
            setConfiguredModel(health.model);
          }
        })
        .catch(() => {
          if (active) setApiOnline(false);
        });
    };
    checkApi();
    const timer = window.setInterval(checkApi, 30_000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  function startNewChat() {
    setPage("setup");
  }

  function startNewGeneralChat() {
    localStorage.removeItem(GENERAL_THREAD_STORAGE_KEY);
    setGeneralThreadId(createThreadId());
    setPage("general");
  }

  function startResearch(question: string, enableWebSearch: boolean) {
    localStorage.removeItem(THREAD_STORAGE_KEY);
    setThreadId(createThreadId());
    setPendingResearch({ question, enableWebSearch });
    setPage("chat");
  }

  return (
    <div className={`app-shell min-h-screen ${page === "chat" || page === "general" ? "chat-shell" : ""}`}>
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><FlaskConical size={18} strokeWidth={2} /></div>
          <div className="brand-copy"><span>fieldnotes</span><small>Research workspace</small></div>
        </div>
        <button className="new-chat" onClick={startNewChat} title="Start new research">
          <Plus size={16} /> Start research
        </button>
        <div className="nav-label">WORKSPACE</div>
        <button className={`nav-item ${page === "chat" ? "active" : ""}`} aria-label="Chat" title="Chat" aria-current={page === "chat" ? "page" : undefined} onClick={() => setPage("chat")}>
          <Sparkles size={16} /><span>Chat</span>
        </button>
        <button className={`nav-item ${page === "documents" ? "active" : ""}`} aria-label="Knowledge base" title="Knowledge base" aria-current={page === "documents" ? "page" : undefined} onClick={() => setPage("documents")}>
          <BookOpenText size={16} /><span>Knowledge Base</span>
        </button>
        <button
          className={`nav-item ${page === "research" ? "active" : ""}`}
          aria-label="Multi-agent research"
          title="Multi-agent research"
          aria-current={page === "research" ? "page" : undefined}
          onClick={() => setPage("research")}
        >
          <Bot size={16} /><span>Multi-agent research</span>
        </button>
        <button
          className={`nav-item ${page === "general" ? "active" : ""}`}
          aria-label="General chat"
          title="General chat"
          aria-current={page === "general" ? "page" : undefined}
          onClick={() => setPage("general")}
        >
          <MessageCircle size={16} /><span>General chat</span>
        </button>

        <div className="sidebar-bottom">
          <div className="model-card">
            <div className="model-icon"><Sparkles size={15} /></div>
            <div className="model-copy"><span>AI model</span><strong>{configuredModel}</strong></div>
          </div>
          <div className="profile">
            <div className="avatar">
              <img src={user.image_url} alt="" />
            </div>
            <div className="profile-copy"><strong>{userLabel}</strong><span>Shared workspace</span></div>
          </div>
        </div>
      </aside>

      <main className={`main-panel ${page === "chat" || page === "general" ? "chat-main-panel" : ""}`}>
        <header className="topbar">
          <div className="workspace-heading">
            <strong>{page === "documents" ? "Knowledge base"
              : page === "setup" ? "New research"
                : page === "research" ? "Research activity"
                  : page === "general" ? "General chat"
                  : "Your research workspace"}</strong>
            <span>{page === "documents"
              ? "Manage the shared documents used to ground research answers."
              : page === "setup"
                ? "Define your research question and choose whether to include web sources."
                : page === "research"
                  ? "See the agents and the latest workflow results for this conversation."
                  : page === "general"
                    ? "Search the web automatically and get answers with links. Your local documents are not used."
                  : "Get comprehensive research, analysis and evidence-based recommendations using multiple AI agents."}</span>
          </div>
          <div className="top-actions">
            {page === "general" && (
              <button className="logout-button general-new-chat" onClick={startNewGeneralChat}>
                <Plus size={14} /><span>New chat</span>
              </button>
            )}
            <div className={`connection ${apiOnline ? "online" : "offline"}`}>
              <span className="connection-dot" /> {apiOnline ? "Connected" : "API offline"}
            </div>
            <div className="top-profile" title={userLabel}>
              <img src={user.image_url} alt="" />
              <span>{userLabel}</span>
            </div>
            <button className="logout-button" onClick={onLogout} aria-label="Log out">
              <LogOut size={14} /><span>Log out</span>
            </button>
          </div>
        </header>
        {(page === "chat" || page === "general") && (
          <Chat
            key={page === "general" ? generalThreadId : threadId}
            mode={page === "general" ? "general" : "research"}
            threadId={page === "general" ? generalThreadId : threadId}
            initialResearch={page === "chat" ? pendingResearch ?? undefined : undefined}
            onInitialResearchConsumed={() => setPendingResearch(null)}
          />
        )}
        {page === "documents" && <Documents />}
        {page === "setup" && (
          <ResearchSetup onStartResearch={startResearch} />
        )}
        {page === "research" && (
          <WorkflowDashboard threadId={threadId} />
        )}
        <footer className="app-footer">
          <div className="footer-brand">
            <span>© {new Date().getFullYear()} fieldnotes</span>
          </div>
          <nav className="footer-links" aria-label="Social and legal links">
            <a className="footer-social footer-whatsapp" href="https://www.whatsapp.com/" target="_blank" rel="noreferrer" aria-label="WhatsApp" title="WhatsApp">
              <MessageCircle size={16} />
            </a>
            <a className="footer-social footer-youtube" href="https://www.youtube.com/" target="_blank" rel="noreferrer" aria-label="YouTube" title="YouTube">
              <Youtube size={16} />
            </a>
            <a className="footer-social footer-facebook" href="https://www.facebook.com/" target="_blank" rel="noreferrer" aria-label="Facebook" title="Facebook">
              <Facebook size={16} />
            </a>
            <a className="footer-social footer-twitter" href="https://x.com/" target="_blank" rel="noreferrer" aria-label="Twitter" title="Twitter">
              <Twitter size={16} />
            </a>
            
          </nav>
        </footer>
      </main>
    </div>
  );
}
