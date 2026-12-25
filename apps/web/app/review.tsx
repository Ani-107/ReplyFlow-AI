import { Decision, useReview } from "./operations";
import { Sources } from "./evidence";
import { useEffect, useState } from "react";
import { ArrowLeft, Check, CalendarClock, Sparkles, Flag } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Avatar, Badge, when, type Row, type Update } from "./shared";

export default function Review({
  r,
  account,
  update: commit,
  apply,
  back,
  guide,
}: {
  r: Row;
  account?: import("./shared").Account;
  update: Update;
  apply: (r: Row) => void;
  back: () => void;
  guide: string;
}) {
  const review = useReview(r);
  const update: Update = (a, v) =>
    commit(a, v, {
      checks: review.checks,
      note: review.note,
      category: review.category,
    });
  const ready =
    review.detail?.version === r.version &&
    !review.detail.assessment.blocked &&
    review.detail.assessment.checks.every((c) => review.checks.includes(c));
  const [draft, setDraft] = useState(r.draft),
    [date, setDate] = useState("");
  const [mode, setMode] = useState<{
    mode: string;
    ready: boolean;
    model: string;
  } | null>(null);
  const [busy, work] = useState(""),
    [error, fail] = useState(""),
    [last, retry] = useState(""),
    [past, history] = useState<
      {
        operation: string;
        status: string;
        model: string;
        result?: { response_body: string };
      }[]
    >([]);
  useEffect(() => {
    const controller = new AbortController();
    Promise.all(
      ["status", "history/" + r.email_id].map(async (path) => {
        const resp = await fetch("/api/ai/" + path, {
          signal: controller.signal,
          cache: "no-store",
        });
        if (!resp.ok) throw Error();
        return resp.json();
      }),
    )
      .then(([cfg, versions]) => {
        setMode(cfg);
        history(versions);
      })
      .catch(() => {
        if (!controller.signal.aborted)
          fail("AI services unavailable. Refresh your session.");
      });
    return () => controller.abort();
  }, [r.email_id]);
  const ai = r.ai;
  async function processEmail(action: string) {
    if (busy || !mode) return;
    if (draft !== r.draft) {
      fail("Save your edits before running AI.");
      retry("");
      return;
    }
    const replace =
      action !== "analyze" &&
      (r.human_edit || r.history.some((x) => x.action === "save"));
    if (
      replace &&
      !confirm("Replace the saved human draft with a new suggestion?")
    )
      return;
    if (
      mode.mode === "live" &&
      !confirm(
        "Run one paid live test for " +
          r.email_id +
          " using " +
          mode.model +
          "?",
      )
    )
      return;
    work(action);
    fail("");
    retry(action);
    try {
      const response = await fetch("/api/ai/" + action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          version: r.version,
          email_id: r.email_id,
          confirm_live: mode.mode === "live",
          replace_draft: !!replace,
        }),
      });
      const value = await response.json();
      if (!response.ok) {
        fail(
          typeof value.detail === "string"
            ? value.detail
            : "Unable to process this request.",
        );
        return;
      }
      if (action !== "analyze") setDraft(value.draft);
      apply(value);
    } catch {
      fail("Connection interrupted. Check history before retrying.");
    } finally {
      work("");
    }
  }
  const disabled = !mode?.ready || !!busy || r.approved;
  const editable =
    !r.approved && !r.hold && r.status !== "Closed" && r.status !== "Rejected";
  return (
    <>
      <button onClick={back} className="link mb-5">
        <ArrowLeft />
        Back to list
      </button>
      <div className="heading">
        <h1>{r.subject}</h1>
        <Badge s={r.status} />
        {account?.role === "ADMIN" && (
          <label>
            Assign to{" "}
            <select
              aria-label="Assign to"
              value={r.assigned ?? ""}
              onChange={(e) => update("assign", e.target.value)}
            >
              <option value="" disabled>
                Choose employee
              </option>
              {account.members
                .filter((m) => m.active)
                .map((m) => (
                  <option key={m.user_id} value={m.user_id}>
                    {m.name} · {m.role}
                  </option>
                ))}
            </select>
          </label>
        )}
      </div>
      <div className="aiGrid">
        <div className="space-y-4">
          <section className="card box">
            <div className="flex items-center gap-3">
              <Avatar r={r} />
              <div>
                <strong>{r.name}</strong>
                <p>{r.email}</p>
              </div>
            </div>
            <p className="mt-3">
              {when(r.received)} · {r.email_id} · {r.thread_id}
            </p>
            {r.conversation_history.length > 0 && (
              <section className="mt-4 rounded-lg bg-slate-50 p-4">
                <strong>Conversation history</strong>
                {r.conversation_history.map((h) => (
                  <div key={h.message_id} className="mt-4">
                    <p>
                      {h.sender === "customer" ? r.name : "BrightNest"} ·{" "}
                      {when(h.at)}
                    </p>
                    <div className="whitespace-pre-wrap mt-1">{h.body}</div>
                  </div>
                ))}
              </section>
            )}
            {r.conversation_history.length > 0 && (
              <p className="mt-5">Latest message</p>
            )}
            <div className="whitespace-pre-wrap my-6 leading-6">{r.body}</div>
            <div className="flex gap-2 flex-wrap">
              {!r.hold && !r.approved && r.status !== "In review" && (
                <Button variant="outline" onClick={() => update("review")}>
                  {r.status === "Closed" ? "Reopen" : "Mark in review"}
                </Button>
              )}
              {r.status !== "Closed" && (
                <Button variant="outline" onClick={() => update("close")}>
                  Close inquiry
                </Button>
              )}
              {!r.hold && (
                <Button
                  variant="outline"
                  onClick={() => update("escalate", draft)}
                >
                  <Flag />
                  Escalate
                </Button>
              )}
            </div>
          </section>
          <section className="card box">
            <h2>
              <CalendarClock />
              Follow-up reminder
            </h2>
            {r.due && <p className="mt-3">Scheduled for {when(r.due)}</p>}
            {!r.hold && r.status !== "Closed" ? (
              <>
                <div className="flex gap-2 mt-4 flex-wrap">
                  <input
                    type="datetime-local"
                    aria-label="Follow-up date"
                    value={date}
                    onChange={(e) => setDate(e.target.value)}
                  />
                  <Button
                    variant="outline"
                    disabled={!date}
                    onClick={() =>
                      update("schedule", new Date(date).toISOString())
                    }
                  >
                    {r.due ? "Reschedule" : "Schedule"}
                  </Button>
                </div>
                {r.approved && !r.due && (
                  <button className="link mt-3" onClick={() => update("reply")}>
                    Simulate customer reply
                  </button>
                )}
                {r.due && (
                  <div className="mt-3 flex flex-wrap gap-4">
                    <button className="link" onClick={() => update("cancel")}>
                      Cancel reminder
                    </button>
                    <button className="link" onClick={() => update("reply")}>
                      Simulate customer reply
                    </button>
                  </div>
                )}
              </>
            ) : (
              <p className="mt-2">Reminders paused</p>
            )}
          </section>
        </div>
        <div className="space-y-4">
          <section className="card box intelligence">
            <h2>
              <Sparkles className="text-blue-600" /> AI analysis
            </h2>
            <div className="flex items-center gap-2 flex-wrap my-4">
              <span className="badge New">
                {mode?.mode === "live" ? "Live AI" : "Simulated AI"}
              </span>
              <small>{mode?.model}</small>
            </div>
            {mode && !mode.ready && (
              <p role="alert">
                Live configuration unavailable. Check the server model, key and
                authentication.
              </p>
            )}
            <Button
              className="w-full"
              variant="outline"
              disabled={
                disabled ||
                (!!ai &&
                  r.ai_meta?.mode === mode?.mode &&
                  r.ai_meta?.model === mode?.model)
              }
              onClick={() => processEmail("analyze")}
            >
              {busy === "analyze"
                ? "Analyzing…"
                : ai
                  ? "Analyzed"
                  : "Analyze Email"}
            </Button>
            {busy && (
              <p className="mt-3" role="status">
                Processing {r.email_id}…
              </p>
            )}
            {error && (
              <div
                role="alert"
                className="rounded-lg p-3 mt-3 bg-red-50 text-red-800"
              >
                {error}
                {last && (
                  <button
                    className="link mt-2"
                    onClick={() => processEmail(last)}
                  >
                    Retry
                  </button>
                )}
              </div>
            )}
            {ai ? (
              <>
                <div className="my-4">
                  <strong>{ai.classification}</strong>
                  <p className="mt-1">{ai.primary_intent}</p>
                  {ai.secondary_intents.length > 0 && (
                    <p>Also · {ai.secondary_intents.join(", ")}</p>
                  )}
                </div>
                <div className="flex gap-2 flex-wrap capitalize">
                  <span className="badge In">{ai.priority} priority</span>
                  <span className="badge New">{ai.sentiment}</span>
                </div>
                <p className="mt-3">{ai.explanation}</p>
                {ai.escalation_reason && (
                  <p className="Escalated rounded-lg p-3 mt-3">
                    {ai.escalation_reason}
                  </p>
                )}
                <h3>Requirements</h3>
                {Object.entries(ai.extracted_fields)
                  .filter(([, v]) => v !== null)
                  .map(([k, v]) => (
                    <div className="requirement" key={k}>
                      <p>{k.replaceAll("_", " ")}</p>
                      <span>{v}</span>
                    </div>
                  ))}
                {ai.resolved_date && <p>Pacific date · {ai.resolved_date}</p>}
                <h3>Missing information</h3>
                <p>
                  {ai.missing_fields.join(", ").replaceAll("_", " ") ||
                    "No gaps flagged"}
                </p>
                {ai.uncertainty_reasons.map((u) => (
                  <p key={u}>{u}</p>
                ))}
                <h3>Next step</h3>
                <p>{ai.recommended_action}</p>
                <p className="mt-5">
                  {r.ai_meta?.mode === "live" ? "Live" : "Simulated"} ·{" "}
                  {r.ai_meta?.latency_ms} ms ·{" "}
                  {(r.ai_meta?.input_tokens ?? 0) +
                    (r.ai_meta?.output_tokens ?? 0)}{" "}
                  tokens
                </p>
              </>
            ) : (
              <>
                <p className="mt-4">Simulated inbox preview</p>
                <div className="facts">
                  {Object.entries({
                    Classification: r.kind,
                    Service: r.service,
                    Area: r.area,
                    Bedrooms: r.rooms,
                  }).map(([k, v]) => (
                    <div key={k}>
                      <p>{k}</p>
                      {v || "Not specified"}
                    </div>
                  ))}
                </div>
              </>
            )}
            <Sources
              key={r.version}
              email={r.email_id}
              edited={draft !== r.draft}
            />
            {past.length > 0 && (
              <details className="mt-4">
                <summary>AI history ({past.length})</summary>
                {past.map((x, i) => (
                  <div key={i} className="mt-3">
                    <strong>
                      {x.operation} · {x.status}
                    </strong>
                    <p>{x.model}</p>
                    {x.result?.response_body && x.operation !== "analyze" && (
                      <p className="whitespace-pre-wrap mt-2">
                        {x.result.response_body}
                      </p>
                    )}
                  </div>
                ))}
              </details>
            )}
          </section>
        </div>
        <div className="space-y-4">
          <section className="card box">
            <h2>
              Suggested reply{" "}
              <small>
                {r.human_edit
                  ? "Staff edit"
                  : r.draft_meta?.mode === "live"
                    ? "Live AI"
                    : "Simulated AI"}
              </small>
            </h2>
            {!r.approved && !r.hold && (
              <div className="flex flex-wrap gap-2 mt-4">
                <Button
                  disabled={disabled || !!r.draft_meta}
                  onClick={() => processEmail("generate-draft")}
                >
                  {busy === "generate-draft" ? "Generating…" : "Generate Draft"}
                </Button>
                <Button
                  variant="outline"
                  disabled={disabled}
                  onClick={() => processEmail("regenerate")}
                >
                  {busy === "regenerate" ? "Regenerating…" : "Regenerate"}
                </Button>
              </div>
            )}
            {r.subject_draft && <p className="mt-3">{r.subject_draft}</p>}
            {r.kind === "Spam" && (
              <p className="mt-4">Quarantined · No reply</p>
            )}
            {r.hold && r.draft && (
              <div className="whitespace-pre-wrap my-4">{r.draft}</div>
            )}
            <Decision review={review} r={r} account={account} update={update} />
            {r.hold ? (
              r.approved ? (
                <p>Approved · Simulation only. No email was sent.</p>
              ) : (!account || account?.role === "MANAGER") &&
                r.status === "Escalated" &&
                r.kind !== "Spam" ? (
                <div className="mt-4">
                  <strong>Manager acknowledgment</strong>
                  <p className="my-4">
                    Thank you for your message. We have flagged this for manager
                    review. Please do not email card details or entry codes.
                  </p>
                  <Button disabled={!ready} onClick={() => update("approve")}>
                    Approve acknowledgment
                  </Button>{" "}
                  <Button variant="outline" onClick={() => update("reject")}>
                    Reject
                  </Button>
                </div>
              ) : (
                <p className="mt-4">
                  Manager review required. Draft approval and reminders are
                  blocked.
                </p>
              )
            ) : (
              <>
                <p className="mt-4">To {r.email}</p>
                <textarea
                  aria-label="Response draft"
                  readOnly={(!editable && !r.approved) || !!busy}
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                />
                {r.approved && draft !== r.draft && (
                  <Button onClick={() => update("save", draft)}>
                    Save changes and invalidate approval
                  </Button>
                )}
                {r.approved ? (
                  <p>Approved · Simulation only. No email was sent.</p>
                ) : (
                  editable &&
                  !busy && (
                    <>
                      <details>
                        <summary>Approved wording and edit options</summary>
                        <p className="my-3">{guide}</p>
                        <p>
                          Use Hi, Hello or Dear followed by the first name. You
                          can replace the opening with “Thank you for contacting
                          us.” or “Thanks for your message!” Save other changes
                          for manager review.
                        </p>
                      </details>
                      <div className="flex flex-wrap mt-4 gap-2">
                        <Button
                          disabled={
                            !ready ||
                            draft !== r.draft ||
                            !draft.trim() ||
                            !!busy
                          }
                          onClick={() => update("approve", draft)}
                        >
                          <Check />
                          Approve
                        </Button>
                        <Button
                          variant="outline"
                          onClick={() => update("save", draft)}
                        >
                          Save draft
                        </Button>
                        <Button
                          variant="outline"
                          onClick={() => update("reject")}
                        >
                          Reject
                        </Button>
                      </div>
                    </>
                  )
                )}
              </>
            )}
          </section>
          <section className="card box">
            <h2>Activity</h2>
            {r.history
              .slice()
              .reverse()
              .map((a, i) => (
                <p key={i} className="mt-3 capitalize">
                  {a.action} · {a.actor} · {when(a.at)}
                </p>
              ))}
          </section>
        </div>
      </div>
    </>
  );
}
