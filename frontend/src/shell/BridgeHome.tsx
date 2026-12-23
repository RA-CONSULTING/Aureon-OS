import { lazy, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { HASH_REDIRECTS } from "./nav";

const BridgeConsolePage = lazy(() => import("@/AureonOSConsole"));

/**
 * Home route ("/") wrapper: honors legacy #hash deep links (e.g. #repo-map,
 * #trading) before mounting the zero-scroll Ship Bridge Console.
 */
export default function BridgeHome() {
  const navigate = useNavigate();

  useEffect(() => {
    const hash = window.location.hash.split("/")[0];
    const target = HASH_REDIRECTS[hash];
    if (target) {
      const [path, keepHash] = target.split("#");
      navigate(path || "/", { replace: true });
      window.location.hash = keepHash ? `#${keepHash}` : "";
    }
  }, [navigate]);

  return <BridgeConsolePage />;
}
