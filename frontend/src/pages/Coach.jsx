/* eslint-disable react/prop-types */
import { useMemo, useState } from "react";
import { apiClient } from "../api/client.js";
import { errorMessage } from "../api/errors.js";
import "./Coach.css";

function chapterFromLocation() {
  try {
    const raw = new URLSearchParams(window.location.search).get("chapter");
    const value = Number(raw);
    return Number.isInteger(value) && value >= 1 && value <= 14 ? value : null;
  } catch {
    return null;
  }
}

export default function Coach({ instanceId, transformation }) {
  const initialChapter = useMemo(() => chapterFromLocation(), []);
  const interviewsEnabled = Boolean(transformation?.inbox && !transformation.inbox.requests_hidden);
  const personas = interviewsEnabled ? (transformation?.inbox?.personas || []) : [];
  const [tab, setTab] = useState("book");
  const [question, setQuestion] = useState("");
  const [coach, setCoach] = useState({ loading: false, data: null, error: "" });
  const [personaKey, setPersonaKey] = useState(personas[0]?.key || "");
  const [persona, setPersona] = useState({ loading: false, data: null, error: "" });

  async function askCoach(event) {
    event.preventDefault();
    const text = question.trim();
    if (text.length < 3) {
      setCoach({ loading: false, data: null, error: "Type a concept question first." });
      return;
    }
    setCoach({ loading: true, data: null, error: "" });
    try {
      const response = await apiClient.post(`/instances/${instanceId}/coach`, { question: text });
      setCoach({ loading: false, data: response.data, error: "" });
    } catch (error) {
      setCoach({ loading: false, data: null, error: errorMessage(error, "The coach could not answer that question.") });
    }
  }

  async function askPersona(key) {
    const target = key || personaKey;
    if (!target || !instanceId) return;
    setPersonaKey(target);
    setPersona({ loading: true, data: null, error: "" });
    try {
      const response = await apiClient.get(`/instances/${instanceId}/transformation/persona/${target}`);
      setPersona({ loading: false, data: response.data, error: "" });
    } catch (error) {
      setPersona({ loading: false, data: null, error: errorMessage(error, "The stakeholder reply could not be loaded.") });
    }
  }

  const data = coach.data;
  const pdata = persona.data;
  return (
    <div className="coach-page">
      <section className="coach-intro">
        <div>
          <p className="coach-eyebrow">AI teaching support · non-scoring</p>
          <h2>Ask for an explanation, not a recommendation</h2>
          <p className="coach-muted">
            {interviewsEnabled
              ? "The textbook coach explains concepts from your course's active chapters. Stakeholder interviews role-play authored case characters from your team's current state. Neither changes a score or tells you what to choose."
              : "The textbook coach explains concepts from your course's active chapters. It never changes a score or tells you what to choose."}
          </p>
        </div>
        {initialChapter && (
          <div className="coach-focus">
            <span>From your debrief</span>
            <strong>Chapter {initialChapter}</strong>
          </div>
        )}
      </section>

      {interviewsEnabled && (
        <div className="coach-tabs" role="tablist" aria-label="AI teaching tools">
          <button type="button" role="tab" aria-selected={tab === "book"} className={`coach-tab${tab === "book" ? " is-on" : ""}`} onClick={() => setTab("book")}>
            Textbook coach
          </button>
          <button type="button" role="tab" aria-selected={tab === "people"} className={`coach-tab${tab === "people" ? " is-on" : ""}`} onClick={() => setTab("people")}>
            Stakeholder interviews {personas.length ? <span className="coach-count">{personas.length}</span> : null}
          </button>
        </div>
      )}

      {tab === "book" && (
        <section className="coach-card" aria-label="Textbook coach">
          <form className="coach-form" onSubmit={askCoach}>
            <label htmlFor="coach-question">Ask a concept question</label>
            <div className="coach-input-row">
              <input
                id="coach-question"
                type="text"
                value={question}
                maxLength={1000}
                placeholder={initialChapter ? `What does Chapter ${initialChapter} explain about this topic?` : "How do databases reduce data redundancy?"}
                onChange={(event) => setQuestion(event.target.value)}
              />
              <button type="submit" className="coach-primary" disabled={coach.loading}>
                {coach.loading ? "Thinking…" : "Ask the coach"}
              </button>
            </div>
            <p className="coach-muted coach-small">
              The coach uses only the retrieved textbook passages from the chapters your instructor has assigned.
            </p>
          </form>

          {coach.error && <p className="coach-error" role="alert">{coach.error}</p>}
          {data && (
            <article className="coach-answer" aria-label="Coach answer">
              <div className="coach-answer-head">
                <span className={`coach-badge${data.deterministic_fallback ? " is-fallback" : ""}`}>
                  {data.deterministic_fallback ? "Authored fallback (AI off or unavailable)" : "AI narration · non-scoring"}
                </span>
                <span className="coach-muted coach-small">
                  Active chapters: {(data.active_chapters || []).join(", ") || "—"}
                </span>
              </div>
              <p className="coach-answer-text">{data.text}</p>
              {(data.sources || []).length > 0 && (
                <div className="coach-sources">
                  <h3>Passages considered</h3>
                  <ul>
                    {data.sources.map((source, index) => (
                      <li key={`${source.chunk_id || source.chapter}-${index}`}>
                        <div className="coach-source-head">
                          <strong>Chapter {source.chapter}</strong>
                          <span>{source.section || "Textbook passage"}</span>
                          {source.chunk_id && <code>{source.chunk_id}</code>}
                        </div>
                        <p>{source.content}</p>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </article>
          )}
        </section>
      )}

      {tab === "people" && (
        <section className="coach-card" aria-label="Stakeholder interviews">
          {personas.length === 0 ? (
            <p className="coach-muted">This case has no interview roster in its Inbox configuration.</p>
          ) : (
            <div className="coach-people-grid">
              <div className="coach-roster">
                <h3>Interview roster</h3>
                <p className="coach-muted coach-small">Choose a stakeholder. The reply is grounded in your team&apos;s current round evidence and is narration only.</p>
                <div className="coach-personas">
                  {personas.map((person) => (
                    <button
                      key={person.key}
                      type="button"
                      className={`coach-persona${personaKey === person.key ? " is-on" : ""}`}
                      onClick={() => askPersona(person.key)}
                      disabled={persona.loading}
                    >
                      <strong>{person.name}</strong>
                      <span>{person.role}</span>
                      <small>{person.level_label}{person.unit ? ` · ${person.unit}` : ""}</small>
                    </button>
                  ))}
                </div>
              </div>
              <div className="coach-persona-panel">
                {persona.loading && <p className="coach-muted">Loading the stakeholder reply…</p>}
                {persona.error && <p className="coach-error" role="alert">{persona.error}</p>}
                {!persona.loading && !pdata && !persona.error && (
                  <p className="coach-muted">Pick a stakeholder to ask what is on their mind this round.</p>
                )}
                {pdata && (
                  <article aria-label="Stakeholder reply">
                    <div className="coach-answer-head">
                      <div>
                        <h3>{pdata.persona_name}</h3>
                        <p className="coach-muted coach-small">{pdata.persona_role}{pdata.unit ? ` · ${pdata.unit}` : ""}</p>
                      </div>
                      <span className={`coach-badge${pdata.deterministic_fallback ? " is-fallback" : ""}`}>
                        {pdata.deterministic_fallback ? "Authored fallback (AI off or unavailable)" : "AI role-play · non-scoring"}
                      </span>
                    </div>
                    <p className="coach-answer-text">{pdata.text}</p>
                    <p className="coach-muted coach-small">
                      {pdata.level_label || "Stakeholder"} · Round {pdata.round} · grounded in current team state; never a recommendation.
                    </p>
                  </article>
                )}
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
