/* eslint-disable react/prop-types */
// Sample lesson: a learning view. Students read three screens, then answer
// three questions. Content comes from the case pack (GET .../learning/lessons).
// The score is saved per student and has no effect on the team (design/12 D2).
import { useEffect, useRef, useState } from "react";
import { apiClient } from "../api/client.js";

function progressItem(id) {
  return `lesson.${id.toLowerCase()}`;
}

function savedOf(raw) {
  const answers = raw?.answers && typeof raw.answers === "object" ? raw.answers : {};
  const page = Number.isInteger(raw?.page) && raw.page >= 0 ? raw.page : 0;
  return { page, answers };
}

export default function LessonPage({ instanceId }) {
  const { catalog, items, error } = useLessonCatalog(instanceId);
  if (error) return <section className="controls-empty"><h2>The sample lesson could not be loaded</h2><p>{error}</p></section>;
  if (!catalog) return <div className="loading-state" aria-live="polite"><div className="loading-spinner" /><span>Loading…</span></div>;
  const lesson = catalog.lessons?.[0];
  if (!lesson) return <section className="controls-empty"><h2>This case has no sample lesson</h2><p>The training calendar is separate and is not on this page.</p></section>;
  return <LessonPlayer lesson={lesson} instanceId={instanceId} saved={items?.[progressItem(lesson.id)]} />;
}

function LessonPlayer({ lesson, instanceId, saved }) {
  const [state, setState] = useState(() => savedOf(saved));
  const [saveProblem, setSaveProblem] = useState(false);
  const progressKey = JSON.stringify(state);
  const lastSaved = useRef(null);
  const screens = lesson.screens;
  const questions = lesson.questions;
  const answers = state.answers || {};
  const answered = questions.filter((_, index) => answers[index] !== undefined && answers[index] !== null).length;
  const done = answered === questions.length;
  const inQuiz = state.page >= screens.length && !done;
  const screen = screens[Math.min(state.page, screens.length - 1)];
  const questionIndex = Math.min(Math.max(state.page - screens.length, 0), questions.length - 1);
  const question = questions[questionIndex];
  const score = questions.filter((item, index) => answers[index] === item.answer).length;
  const step = done
    ? "Your score"
    : inQuiz
      ? `Question ${questionIndex + 1} of ${questions.length}`
      : `Screen ${Math.min(state.page, screens.length - 1) + 1} of ${screens.length}`;

  useEffect(() => {
    if (!instanceId) return undefined;
    const item = progressItem(lesson.id);
    if (lastSaved.current === null) lastSaved.current = JSON.stringify(savedOf(saved));
    if (lastSaved.current === progressKey) return undefined;
    const handle = setTimeout(() => {
      apiClient.put(`/instances/${instanceId}/learning/${item}`, { state: JSON.parse(progressKey) })
        .then(() => { lastSaved.current = progressKey; setSaveProblem(false); })
        .catch(() => setSaveProblem(true));
    }, 600);
    return () => clearTimeout(handle);
  }, [instanceId, lesson.id, saved, progressKey]);

  return (
    <div className="ls">
      <header className="pw-head">
        <div className="pw-head__title"><h2>Try a lesson</h2><span className="pw-tag">Laudon ch. 1, Table 1.3</span></div>
        <p className="page-lede">{lesson.lede}</p>
      </header>
      {saveProblem && <p className="pw-warn" role="status">Your answers are not saved yet. They will be saved when the connection is back.</p>}
      <section className="ls-card">
        <div className="ls-bar" style={{ background: lesson.color }}>
          <strong>{lesson.id} · {lesson.title}</strong>
          <span>{step}</span>
        </div>
        <div className="ls-body">
          {!inQuiz && !done && (
            <>
              <h3>{screen.crumb}</h3>
              <div className="ls-table-wrap">
                <table className="grid">
                  <tbody>
                    {screen.rows.map((row) => (
                      <tr key={row.join("|")}>
                        {row.map((cell, index) => <td key={`${cell}-${index}`}>{cell}</td>)}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="ls-say">{screen.say}</p>
              <div className="ls-actions">
                <button type="button" className="btn-primary" onClick={() => setState((current) => ({ ...current, page: current.page + 1 }))}>
                  {state.page >= screens.length - 1 ? "Start the questions" : "Next"}
                </button>
              </div>
            </>
          )}
          {inQuiz && (
            <>
              <h3>{question.q}</h3>
              <div className="ls-opts">
                {question.options.map((option, index) => (
                  <button
                    key={option}
                    type="button"
                    className="ls-opt"
                    onClick={() => setState((current) => ({
                      page: current.page + 1,
                      answers: { ...current.answers, [questionIndex]: index },
                    }))}
                  >
                    {option}
                  </button>
                ))}
              </div>
            </>
          )}
          {done && (
            <>
              <div className="ls-score"><span>{score} of {questions.length}</span> your score</div>
              {questions.map((item, index) => {
                const right = answers[index] === item.answer;
                return (
                  <div key={item.q} className="ls-review">
                    <div className="ls-review__q"><span className={right ? "ls-mark--yes" : "ls-mark--no"}>{right ? "Right" : "Not quite"}</span> {item.q}</div>
                    <p>You chose: {item.options[answers[index]]} · Answer: <strong>{item.options[item.answer]}</strong></p>
                    <p>{item.why}</p>
                  </div>
                );
              })}
              <div className="ls-actions">
                <button type="button" className="btn-secondary" onClick={() => setState({ page: 0, answers: {} })}>Try again</button>
              </div>
            </>
          )}
        </div>
      </section>
    </div>
  );
}

export function useLessonCatalog(instanceId) {
  const [catalog, setCatalog] = useState(null);
  const [items, setItems] = useState({});
  const [error, setError] = useState("");
  useEffect(() => {
    if (!instanceId) return undefined;
    let live = true;
    Promise.all([
      apiClient.get(`/instances/${instanceId}/learning/lessons`),
      apiClient.get(`/instances/${instanceId}/learning`).catch(() => ({ data: { items: {} } })),
    ]).then(([lessons, progress]) => {
      if (!live) return;
      setCatalog(lessons.data);
      setItems(progress.data?.items || {});
    }).catch(() => { if (live) setError("The sample lesson could not be loaded."); });
    return () => { live = false; };
  }, [instanceId]);
  return { catalog, items, error };
}
