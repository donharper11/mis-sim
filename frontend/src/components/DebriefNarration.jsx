/* eslint-disable react/prop-types */
import { useEffect, useState } from "react";
import { apiClient } from "../api/client.js";
import "./DebriefNarration.css";

export default function DebriefNarration({ instanceId }) {
  const [state, setState] = useState({ status: "loading", data: null, error: "" });

  useEffect(() => {
    if (!instanceId) return undefined;
    let active = true;
    setState({ status: "loading", data: null, error: "" });
    apiClient.get(`/instances/${instanceId}/debrief/narration`)
      .then((response) => {
        if (active) setState({ status: "ready", data: response.data, error: "" });
      })
      .catch((error) => {
        if (!active) return;
        if (error?.response?.status === 409) {
          setState({ status: "empty", data: null, error: "" });
          return;
        }
        setState({ status: "error", data: null, error: "The debrief narration could not be loaded." });
      });
    return () => { active = false; };
  }, [instanceId]);

  if (state.status === "empty" || !state.data) {
    if (state.status === "error") {
      return <section className="dn-card" role="alert"><p className="dn-note">{state.error}</p></section>;
    }
    return null;
  }
  const data = state.data;
  const links = Array.isArray(data.sources) ? data.sources : [];
  const fallback = Boolean(data.deterministic_fallback);
  return (
    <section className="dn-card" aria-label="AI debrief narration">
      <div className="dn-head">
        <div>
          <p className="dn-eyebrow">Debrief narration</p>
          <h2>Round {data.round} · what the computed evidence shows</h2>
        </div>
        <span className={`dn-status${fallback ? " is-fallback" : ""}`}>
          {fallback ? "Authored summary (AI off or unavailable)" : "AI narration · non-scoring"}
        </span>
      </div>
      <p className="dn-text">{data.text}</p>
      <p className="dn-note">
        This narration explains the stored round result and never recomputes scores, advises a plan, or changes the simulation.
      </p>
      {links.length > 0 && (
        <div className="dn-links" aria-label="Related textbook chapters">
          <span className="dn-links-label">Textbook links</span>
          {links.map((link) => (
            <a key={link.chapter} href={link.href} className="dn-link">
              Chapter {link.chapter} · {link.title}
            </a>
          ))}
        </div>
      )}
    </section>
  );
}
