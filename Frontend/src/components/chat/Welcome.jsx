import "./Welcome.css";

/** Top of the thread: what SchemeSetu does, in one look. */
export default function Welcome() {
  return (
    <header className="welcome">
      <h1>Find the government schemes meant for you</h1>
      <p className="welcome-lede">
        Answer ten short questions. I'll check your details against central and state schemes, show how likely you are to
        qualify for each one, and walk you through applying.
      </p>
      <p className="welcome-fine">Free to use. Your answers stay on this device unless you sign in.</p>
    </header>
  );
}
