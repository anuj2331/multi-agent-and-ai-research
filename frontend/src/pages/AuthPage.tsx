import { useState, type FormEvent } from "react";
import { FlaskConical, ShieldCheck } from "lucide-react";
import {
  ApiError,
  loginAccount,
  registerAccount,
  type AuthSession,
} from "../services/api";

export type AuthMode = "login" | "register";

export default function AuthPage({
  mode,
  onModeChange,
  onAuthenticated,
  sessionError,
}: {
  mode: AuthMode;
  onModeChange: (mode: AuthMode) => void;
  onAuthenticated: (session: AuthSession) => void;
  sessionError: string;
}) {
  const [requestError, setRequestError] = useState("");
  const [requestErrorStatus, setRequestErrorStatus] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [email, setEmail] = useState("");
  const isRegister = mode === "register";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRequestError("");
    setRequestErrorStatus(null);
    const form = new FormData(event.currentTarget);
    if (isRegister) {
      const image = form.get("image");
      if (image instanceof File && image.size > 5 * 1024 * 1024) {
        setRequestError("The profile image must be 5 MB or smaller.");
        return;
      }
      if (
        image instanceof File &&
        image.size > 0 &&
        !["image/png", "image/jpeg", "image/webp", "image/gif"].includes(image.type)
      ) {
        setRequestError("Choose a PNG, JPEG, WEBP, or GIF profile image.");
        return;
      }
    }
    setIsLoading(true);
    const username = String(form.get("username") || "");
    const email = String(form.get("email") || "");
    const password = String(form.get("password") || "");
    const image = form.get("image");
    try {
      let session: AuthSession;
      if (isRegister) {
        if (!(image instanceof File) || image.size === 0) {
          throw new Error("Choose a profile image to continue.");
        }
        session = await registerAccount(username, email, password, image);
      } else {
        session = await loginAccount(email, password);
      }
      onAuthenticated(session);
    } catch (error) {
      if (error instanceof ApiError) setRequestErrorStatus(error.status);
      setRequestError(
        error instanceof ApiError || error instanceof Error
          ? error.message
          : "Could not complete sign in.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="auth-shell">
      <aside className="auth-story">
        <div className="auth-story-brand">
          <span className="brand-mark"><FlaskConical size={18} /></span>
          <span>fieldnotes</span>
        </div>
        <div className="auth-story-content">
          <span className="auth-story-eyebrow">THINK CLEARLY. DECIDE CONFIDENTLY.</span>
          <h2>Make room for<br />better questions.</h2>
          <p>Bring your notes together, explore evidence, and turn complex decisions into clear next steps.</p>
          <div className="auth-story-points">
            <span><ShieldCheck size={16} /> Your own research, in one place</span>
            <span><FlaskConical size={16} /> A thoughtful multi-agent workflow</span>
          </div>
        </div>
        <span className="auth-story-footer">A focused space for your next big idea.</span>
      </aside>
      <section className="auth-card">
        <div className="auth-brand">
          <span className="brand-mark"><FlaskConical size={18} /></span>
          <span>fieldnotes</span>
        </div>
        <div className="auth-icon"><ShieldCheck size={19} /></div>
        <span className="welcome-kicker"><span className="kicker-line" /> SHARED RESEARCH WORKSPACE</span>
        <h1>{isRegister ? "Create your account" : "Welcome back"}</h1>
        <p className="auth-description">
          {isRegister
            ? "Create an account to join the shared research workspace."
            : "Sign in to continue to your shared research workspace."}
        </p>

        {requestError && (
          <div className="auth-error" role="alert">
            <p>{requestError}</p>
            {isRegister && requestErrorStatus === 409 && (
              <button
                type="button"
                className="auth-error-action"
                onClick={() => {
                  setRequestError("");
                  setRequestErrorStatus(null);
                  onModeChange("login");
                }}
              >
                Log in with your existing account
              </button>
            )}
            {!isRegister && requestErrorStatus === 401 && (
              <button
                type="button"
                className="auth-error-action"
                onClick={() => {
                  setRequestError("");
                  setRequestErrorStatus(null);
                  onModeChange("register");
                }}
              >
                Create a new account
              </button>
            )}
          </div>
        )}
        {!requestError && sessionError && <p className="auth-error" role="alert">{sessionError}</p>}
        <form className="auth-form" onSubmit={(event) => void submit(event)}>
          {isRegister && (
            <>
              <label>
                Username
                <input name="username" type="text" autoComplete="username" minLength={2} maxLength={50} required />
              </label>
              <label>
                Profile image
                <input name="image" type="file" accept="image/png,image/jpeg,image/webp,image/gif" required />
              </label>
            </>
          )}
          <label>
            Email
            <input
              name="email"
              type="email"
              autoComplete="email"
              maxLength={254}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete={isRegister ? "new-password" : "current-password"}
              minLength={isRegister ? 8 : 1}
              maxLength={128}
              required
            />
          </label>
          <button className="auth-primary" type="submit" disabled={isLoading}>
            {isLoading ? "Please wait..." : isRegister ? "Create account" : "Log in"}
          </button>
        </form>
        <p className="auth-switch">
          {isRegister ? "Already have an account?" : "New to fieldnotes?"}{" "}
          <button
            className="auth-link"
            onClick={() => {
              setRequestError("");
              setRequestErrorStatus(null);
              onModeChange(isRegister ? "login" : "register");
            }}
          >
            {isRegister ? "Log in" : "Create an account"}
          </button>
        </p>
        <p className="auth-footnote">Local demo accounts are stored in this app's database.</p>
      </section>
      <footer className="auth-page-footer">
        <span>© {new Date().getFullYear()} fieldnotes</span>
        <span>Thoughtful research, all in one place.</span>
      </footer>
    </main>
  );
}
