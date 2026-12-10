import { useEffect, useRef, useState } from "react";
import { useAuth } from "../../hooks/useAuth.jsx";
import Icon from "../common/Icon.jsx";
import "./AuthDialog.css";

/** Sign in or create an account (native <dialog> handles focus and Escape). */
export default function AuthDialog({ open, onClose, onSignedIn }) {
  const dialogRef = useRef(null);
  const { login, register } = useAuth();
  const [mode, setMode] = useState("signin");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  const update = (key) => (event) => {
    setForm((f) => ({ ...f, [key]: event.target.value }));
    setError(null);
  };

  const submit = async (event) => {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      const result =
        mode === "signin" ? await login(form.email, form.password) : await register(form.name, form.email, form.password);
      onSignedIn?.(result);
      setForm({ name: "", email: "", password: "" });
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  };

  const signingIn = mode === "signin";

  return (
    <dialog ref={dialogRef} className="auth" onClose={onClose} aria-labelledby="auth-title">
      <form onSubmit={submit} className="auth-form">
        <div className="auth-head">
          <h2 id="auth-title">{signingIn ? "Sign in" : "Create an account"}</h2>
          <button type="button" className="auth-close" onClick={onClose} aria-label="Close">
            <Icon name="close" />
          </button>
        </div>
        <p className="auth-lede">
          {signingIn
            ? "Your saved details load automatically, so you don't have to answer the questions again."
            : "Save your details and matches so you can come back to them on any device."}
        </p>

        {!signingIn && (
          <label className="auth-field">
            <span>Name</span>
            <input className="field" value={form.name} onChange={update("name")} autoComplete="name" required maxLength={80} />
          </label>
        )}
        <label className="auth-field">
          <span>Email</span>
          <input className="field" type="email" value={form.email} onChange={update("email")} autoComplete="email" required />
        </label>
        <label className="auth-field">
          <span>Password</span>
          <input
            className="field"
            type="password"
            value={form.password}
            onChange={update("password")}
            autoComplete={signingIn ? "current-password" : "new-password"}
            minLength={signingIn ? 1 : 8}
            maxLength={72}
            required
          />
          {!signingIn && <small>At least 8 characters.</small>}
        </label>

        {error && (
          <p className="field-error" role="alert">
            {error}
          </p>
        )}

        <button type="submit" className="btn btn-primary auth-submit" disabled={pending}>
          {pending ? "Please wait…" : signingIn ? "Sign in" : "Create account"}
        </button>
        <p className="auth-switch">
          {signingIn ? "New here? " : "Already have an account? "}
          <button
            type="button"
            className="btn-link"
            onClick={() => {
              setMode(signingIn ? "register" : "signin");
              setError(null);
            }}
          >
            {signingIn ? "Create an account" : "Sign in"}
          </button>
        </p>
      </form>
    </dialog>
  );
}
