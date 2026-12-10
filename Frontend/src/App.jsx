import { useCallback, useEffect, useRef, useState } from "react";
import { saveProfile } from "./api";
import AuthDialog from "./components/auth/AuthDialog.jsx";
import ChatView from "./components/chat/ChatView.jsx";
import Icon from "./components/common/Icon.jsx";
import InkFilter from "./components/common/InkFilter.jsx";
import Logo from "./components/common/Logo.jsx";
import Sidebar from "./components/layout/Sidebar.jsx";
import { useAuth } from "./hooks/useAuth.jsx";
import { useConversation } from "./hooks/useConversation.js";
import { useHealth } from "./hooks/useHealth.js";
import "./App.css";

export default function App() {
  const conversation = useConversation();
  const health = useHealth();
  const { serverProfile } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [authOpen, setAuthOpen] = useState(false);
  const adoptedRef = useRef(false);

  const { state, actions } = conversation;
  const hasAnswers = Object.keys(state.answers).length > 0;

  // returning signed-in user on a fresh device: load their saved details once
  useEffect(() => {
    if (serverProfile && !hasAnswers && !adoptedRef.current) {
      adoptedRef.current = true;
      actions.loadProfile(serverProfile);
    }
  }, [serverProfile, hasAnswers, actions]);

  const handleSignedIn = useCallback(
    (result) => {
      if (state.profile) {
        saveProfile(state.profile).catch(() => {});
      } else if (result.profile && !hasAnswers) {
        adoptedRef.current = true;
        actions.loadProfile(result.profile);
      }
    },
    [state.profile, hasAnswers, actions],
  );

  return (
    <div className="app">
      <InkFilter />
      <a className="skip-link" href="#composer-input">
        Skip to message box
      </a>

      <Sidebar
        conversation={conversation}
        health={health}
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        onSignIn={() => {
          setMenuOpen(false);
          setAuthOpen(true);
        }}
      />
      {menuOpen && <div className="scrim" onClick={() => setMenuOpen(false)} aria-hidden="true" />}

      <div className="app-main">
        <header className="topbar">
          <button type="button" className="topbar-menu" onClick={() => setMenuOpen(true)} aria-label="Open menu">
            <Icon name="menu" />
          </button>
          <Logo />
          {state.schemes.length > 0 && <span className="topbar-count">{state.schemes.length} matches</span>}
        </header>
        <ChatView conversation={conversation} />
      </div>

      <AuthDialog open={authOpen} onClose={() => setAuthOpen(false)} onSignedIn={handleSignedIn} />
    </div>
  );
}
