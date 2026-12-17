import { useState } from "react";
import { loginUser, registerUser } from "../api.js";

export default function AuthForm({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const isRegister = mode === "register";

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      if (isRegister) {
        await registerUser({
          username: username.trim(),
          email: email.trim(),
          password,
        });
      }
      await loginUser(username.trim(), password);
      onAuthenticated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="auth-tabs" role="tablist">
        <button
          type="button"
          className={`auth-tab ${!isRegister ? "auth-tab--active" : ""}`}
          onClick={() => {
            setMode("login");
            setError(null);
          }}
        >
          Sign in
        </button>
        <button
          type="button"
          className={`auth-tab ${isRegister ? "auth-tab--active" : ""}`}
          onClick={() => {
            setMode("register");
            setError(null);
          }}
        >
          Create account
        </button>
      </div>

      {error && <div className="banner banner--error">{error}</div>}

      <form className="profile-form" onSubmit={handleSubmit}>
        <label className="field">
          <span>{isRegister ? "Username" : "Username or email"}</span>
          <input
            type="text"
            required
            autoComplete="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder={isRegister ? "Choose a username" : "Enter username or email"}
          />
        </label>

        {isRegister && (
          <label className="field">
            <span>Email</span>
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </label>
        )}

        <label className="field">
          <span>Password</span>
          <input
            type="password"
            required
            minLength={isRegister ? 8 : 1}
            autoComplete={isRegister ? "new-password" : "current-password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={isRegister ? "At least 8 characters" : "Enter your password"}
          />
        </label>

        <button type="submit" className="btn-primary" disabled={submitting}>
          {submitting
            ? isRegister
              ? "Creating account…"
              : "Signing in…"
            : isRegister
              ? "Create account & sign in"
              : "Sign in"}
        </button>
      </form>
    </div>
  );
}
