// Backend status: reachable? AI answers on? Retries every 20s while unreachable.
import { useEffect, useState } from "react";
import { fetchHealth } from "../api";

export function useHealth() {
  const [health, setHealth] = useState({ state: "checking" });

  useEffect(() => {
    let timer;
    let cancelled = false;
    const check = () => {
      fetchHealth()
        .then((data) => !cancelled && setHealth({ state: "online", ...data }))
        .catch(() => {
          if (cancelled) return;
          setHealth({ state: "offline" });
          timer = setTimeout(check, 20000);
        });
    };
    check();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, []);

  return health;
}
