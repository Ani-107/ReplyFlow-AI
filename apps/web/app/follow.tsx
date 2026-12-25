import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { CalendarClock, FlaskConical, Clock3 } from "lucide-react";
import { Metrics, request } from "./operations";
import type { Row } from "./shared";
type Rule = { enabled: boolean; first: number; next: number; maximum: number };
type Policy = {
  zone: string;
  weekdays: boolean;
  start: number;
  end: number;
  interval: number;
  assignee: string;
  deadline: number;
  rules: Record<string, Rule>;
};
type Draft = {
  checks: string[];
  subject: string;
  body: string;
  options: string[];
  revision: number;
  risk: string;
  next_action: string;
  references: { title: string; version: number }[];
};
type Case = {
  id: string;
  name: string;
  kind: string;
  status: string;
  due: string;
  attempt: number;
  assigned: string;
  contact: string;
  rule: string;
  priority: string;
  reason: string;
  draft?: Draft;
  approval?: object;
  inbox?: string;
  events: {
    id: string;
    action: string;
    status: string;
    at: string;
    actor: string;
    reason: string;
  }[];
};
type State = {
  cases: Record<string, Case>;
  now: string;
  revision: string;
  policy: Policy;
  analytics: Record<string, string>;
  manager: boolean;
  runs: {
    id: string;
    created: number;
    at: string;
    failed: number;
    skipped: number;
  }[];
};
type Act = (action: string, value?: string, key?: string) => void;
function Editor({ c, act }: { c: Case; act: Act }) {
  const d = c.draft!;
  const [checks, tick] = useState<string[]>([]);
  const [value, edit] = useState(d.body);
  return (
    <div className="space-y-3">
      <h2>Review draft · v{d.revision}</h2>
      <p>
        {d.subject} · {d.risk} risk · Simulated AI
      </p>
      <textarea
        aria-label="Follow-up body"
        className="min-h-44"
        value={value}
        onChange={(e) => edit(e.target.value)}
      />
      <select
        aria-label="Reviewed wording"
        value={value}
        onChange={(e) => edit(e.target.value)}
      >
        {d.options.map((v, i) => (
          <option key={v} value={v}>
            Option {i + 1} · {v.split(",")[0]} · {v.split("\n").at(-2)} ·{" "}
            {i % 2 ? "Happy to help" : "No rush"}
          </option>
        ))}
      </select>
      <p>{d.next_action}</p>
      {!c.approval && (
        <fieldset aria-label="Follow-up checks">
          {d.checks.map((k) => (
            <label className="flex gap-2 text-sm mb-2" key={k}>
              <input
                style={{ width: 16, height: 16 }}
                type="checkbox"
                checked={checks.includes(k)}
                onChange={(e) =>
                  tick(
                    e.target.checked
                      ? [...checks, k]
                      : checks.filter((x) => x !== k),
                  )
                }
              />
              {k}
            </label>
          ))}
        </fieldset>
      )}
      {d.references.map((x) => (
        <p key={x.title}>
          {x.title} · v{x.version}
        </p>
      ))}
      <div className="flex flex-wrap gap-2">
        {value !== d.body ? (
          <Button onClick={() => act("edit", value)}>Save changes</Button>
        ) : (
          <>
            {c.approval ? (
              <Button onClick={() => act("deliver")}>
                Simulate approved delivery
              </Button>
            ) : (
              <Button
                disabled={checks.length !== d.checks.length}
                onClick={() => act("approve", JSON.stringify(checks))}
              >
                Approve follow-up
              </Button>
            )}
            <Button
              variant="outline"
              onClick={() => {
                if (confirm("Replace this draft and clear approval?"))
                  act("regenerate");
              }}
            >
              Regenerate
            </Button>
            <Button variant="outline" onClick={() => act("reject")}>
              Reject
            </Button>
          </>
        )}
      </div>
    </div>
  );
}
function Preferences({
  policy,
  save,
}: {
  policy: Policy;
  save: (p: Policy) => void;
}) {
  const [p, set] = useState(policy);
  return (
    <details className="card box">
      <summary>Organization contact rules</summary>
      <form
        className="space-y-3 mt-4"
        onSubmit={(e) => {
          e.preventDefault();
          save(p);
        }}
      >
        <div className="grid gap-3 sm:grid-cols-3">
          {(
            [
              "zone",
              "assignee",
              "start",
              "end",
              "interval",
              "deadline",
            ] as const
          ).map((k) => (
            <label key={k}>
              {
                {
                  zone: "Time zone",
                  assignee: "Assigned employee",
                  start: "Opening hour",
                  end: "Quiet hours start",
                  interval: "Minimum interval (h)",
                  deadline: "Escalate after (h)",
                }[k]
              }
              <input
                type={typeof p[k] === "string" ? "text" : "number"}
                value={p[k]}
                onChange={(e) =>
                  set({
                    ...p,
                    [k]:
                      typeof p[k] === "string"
                        ? e.target.value
                        : +e.target.value,
                  })
                }
              />
            </label>
          ))}
        </div>
        <label>
          <input
            type="checkbox"
            style={{ height: 16, width: 16 }}
            checked={p.weekdays}
            onChange={(e) => set({ ...p, weekdays: e.target.checked })}
          />{" "}
          Weekdays only
        </label>
        {Object.entries(p.rules).map(([name, r]) => (
          <div
            key={name}
            className="grid grid-cols-2 md:grid-cols-4 gap-3 items-center"
          >
            <label>
              <input
                type="checkbox"
                style={{ height: 16, width: 16 }}
                checked={r.enabled}
                onChange={(e) =>
                  set({
                    ...p,
                    rules: {
                      ...p.rules,
                      [name]: { ...r, enabled: e.target.checked },
                    },
                  })
                }
              />{" "}
              {name}
            </label>
            {(["first", "next", "maximum"] as const).map((k) => (
              <label key={k}>
                {k}
                {k === "maximum" ? " attempts" : " delay (h)"}
                <input
                  type="number"
                  min={1}
                  value={r[k]}
                  onChange={(e) =>
                    set({
                      ...p,
                      rules: {
                        ...p.rules,
                        [name]: { ...r, [k]: +e.target.value },
                      },
                    })
                  }
                />
              </label>
            ))}
          </div>
        ))}
        <Button>Save contact rules</Button>
      </form>
    </details>
  );
}
export default function Follow({
  rows,
  open,
}: {
  rows: Row[];
  open: (r: Row) => void;
}) {
  const [data, set] = useState<State>(),
    [key, pick] = useState(rows[0]?.email_id || ""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [tab, choose] = useState("All Follow-Ups"),
    [q, find] = useState(""),
    [page, turn] = useState(0),
    [calendar, toggle] = useState(false),
    [sort, order] = useState("Due date"),
    [date, when] = useState(""),
    [kind, filter] = useState(""),
    [reason, why] = useState("");
  useEffect(() => {
    request("follow-ups")
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  if (!data) return <p>{error || "Loading simulation…"}</p>;
  const state = data,
    c = state.cases[key],
    current = rows.find((x) => x.email_id === key),
    cases = Object.values(state.cases);
  const stamp = (at: string) =>
    at
      ? new Date(at).toLocaleString("en-US", {
          timeZone: state.policy.zone,
          dateStyle: "medium",
          timeStyle: "short",
        })
      : "—";
  const day = (at: string) =>
    at
      ? new Date(at).toLocaleDateString("en-CA", {
          timeZone: state.policy.zone,
        })
      : "No date";
  async function act(action: string, value = "", id = key, policy?: Policy) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      const updated = await request("follow-ups/" + action, {
        revision: state.revision,
        checks: action === "approve" ? JSON.parse(value) : [],
        id,
        value,
        policy,
      });
      set(updated);
      if (action === "reset" || action === "schedule") {
        choose("All Follow-Ups");
        turn(0);
      }
    } catch (e) {
      fail(String(e));
      set(await request("follow-ups"));
    } finally {
      wait(false);
    }
  }
  const active = (x: Case) =>
    !["Completed", "Suppressed", "Cancelled"].includes(x.status);
  const list = cases
    .filter(
      (x) =>
        (tab === "All Follow-Ups" ||
          x.status === tab ||
          (tab === "Due Today" && active(x) && day(x.due) === day(state.now)) ||
          (tab === "Overdue" && active(x) && x.priority === "High")) &&
        (!kind || x.kind === kind) &&
        [x.name, x.id, x.rule, x.assigned]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "Customer"
        ? a.name.localeCompare(b.name)
        : sort === "Priority"
          ? a.priority.localeCompare(b.priority)
          : (a.due || "").localeCompare(b.due || ""),
    );
  const visible = list.slice(page * 10, page * 10 + 10);
  return (
    <div className="space-y-4 mb-6 min-w-0">
      <section className="card box space-y-4 bg-blue-50/40">
        <div className="flex flex-wrap gap-3 justify-between">
          <h2>
            <FlaskConical />
            Simulation playground
          </h2>
          <strong className="text-sm text-blue-800">
            {stamp(state.now)} · {state.policy.zone}
          </strong>
        </div>
        <p>
          Isolated mock mailbox · No real delivery. Start a conversation,
          advance time and process jobs.
        </p>
        <div className="grid gap-2 md:grid-cols-2">
          <select
            aria-label="Synthetic conversation"
            value={key}
            onChange={(e) => {
              pick(e.target.value);
              why("");
              fail("");
            }}
          >
            {rows.map((r) => (
              <option key={r.id} value={r.email_id}>
                {r.email_id} · {r.name} · {r.kind}
              </option>
            ))}
          </select>
          <select
            aria-label="Pending reason"
            disabled={!!c}
            value={reason}
            onChange={(e) => why(e.target.value)}
          >
            <option value="">Use inquiry category</option>
            <option>Missing information</option>
            <option>Decision pending</option>
          </select>
        </div>
        <div className="flex flex-wrap gap-2">
          {!c && (
            <Button
              disabled={busy || !key}
              onClick={() => act("schedule", reason)}
            >
              {current?.kind === "Pricing"
                ? "Simulate outgoing quotation"
                : "Simulate outgoing response"}
            </Button>
          )}
          {[24, 48, 168].map((n) => (
            <Button
              variant="outline"
              key={n}
              onClick={() => act("advance-time", String(n))}
            >
              +{n === 168 ? "7 days" : n + " hours"}
            </Button>
          ))}
          <Button variant="outline" onClick={() => act("next-window")}>
            Next business window
          </Button>
          <Button disabled={busy} onClick={() => act("process-jobs")}>
            <Clock3 />
            Process jobs
          </Button>
          <button
            className="text-sm text-red-700 ml-auto"
            onClick={() => {
              if (confirm("Reset only your simulation and archive this run?"))
                act("reset");
            }}
          >
            Reset simulation
          </button>
        </div>
        {error && (
          <p role="alert" className="text-red-700">
            {error}
          </p>
        )}
        {c && (
          <div className="flex flex-wrap gap-2 border-t border-slate-200 pt-3">
            {Object.entries({
              reply: "Simulate customer reply",
              "opt-out": "Opt out",
              booking: "Booking completed",
              failed: "Failed delivery",
              unknown: "Uncertain delivery",
              automatic: "Out of office",
              ambiguous: "Ambiguous reply",
              complaint: "Complaint",
              refund: "Refund dispute",
              close: "Close conversation",
            }).map(([a, t]) => (
              <Button key={a} variant="outline" onClick={() => act(a)}>
                {t}
              </Button>
            ))}
          </div>
        )}
      </section>
      <details className="card box">
        <summary>
          Simulated engagement analytics · {cases.length} conversations
        </summary>
        <Metrics values={state.analytics} />
        <h2>Scheduler history</h2>
        {state.runs
          .slice()
          .reverse()
          .map((x) => (
            <p key={x.id}>
              {stamp(x.at)} · {x.created} generated · {x.skipped} skipped ·{" "}
              {x.failed} failed
            </p>
          ))}
      </details>
      {state.manager && (
        <Preferences
          policy={state.policy}
          save={(p) => act("policies", "", key, p)}
        />
      )}
      <div className="flex flex-wrap gap-2">
        {[
          "Due Today",
          "Upcoming",
          "Overdue",
          "Awaiting Approval",
          "Approved",
          "Snoozed",
          "Completed",
          "Cancelled",
          "Suppressed",
          "Failed",
          "All Follow-Ups",
        ].map((x) => (
          <Button
            variant={tab === x ? "default" : "outline"}
            key={x}
            onClick={() => {
              choose(x);
              turn(0);
            }}
          >
            {x}
          </Button>
        ))}
      </div>
      <section className="card box space-y-3">
        <div className="grid sm:grid-cols-4 gap-2">
          <input
            placeholder="Search follow-ups"
            value={q}
            onChange={(e) => {
              find(e.target.value);
              turn(0);
            }}
          />
          <select
            aria-label="Inquiry type"
            onChange={(e) => {
              filter(e.target.value);
              turn(0);
            }}
          >
            <option value="">All categories</option>
            {[...new Set(cases.map((x) => x.kind))].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          <select
            aria-label="Sort follow-ups"
            onChange={(e) => order(e.target.value)}
          >
            <option>Due date</option>
            <option>Customer</option>
            <option>Priority</option>
          </select>
          <Button variant="outline" onClick={() => toggle(!calendar)}>
            <CalendarClock />
            {calendar ? "Table" : "Calendar"}
          </Button>
        </div>
        {!list.length && <p>No simulated follow-ups in this view.</p>}
        {calendar ? (
          <div className="grid gap-2 sm:grid-cols-3">
            {[...new Set(visible.map((x) => day(x.due)))].sort().map((k) => (
              <div key={k} className="p-3 bg-slate-50 rounded-lg">
                <strong>{k}</strong>
                {visible
                  .filter((x) => day(x.due) === k)
                  .map((x) => (
                    <button
                      className="text-left text-blue-700 block my-2"
                      key={x.id}
                      onClick={() => pick(x.id)}
                    >
                      {x.name} · {stamp(x.due)} · {x.status}
                    </button>
                  ))}
              </div>
            ))}
          </div>
        ) : (
          visible.map((x) => (
            <button
              className="grid w-full text-left gap-2 sm:grid-cols-4 border-t border-slate-200 py-3"
              key={x.id}
              onClick={() => pick(x.id)}
            >
              <div>
                <strong>{x.name}</strong>
                <p>
                  {x.kind} · {x.id}
                </p>
              </div>
              <div>
                Next · {stamp(x.due)}
                <p>
                  Last · {stamp(x.contact)} ·{" "}
                  {Math.max(
                    0,
                    Math.floor(
                      (Date.parse(state.now) - Date.parse(x.contact)) / 36e5,
                    ),
                  )}
                  h ago
                </p>
              </div>
              <div>
                {x.rule} · #{x.attempt}
                <p>
                  {x.assigned} · {x.priority}
                </p>
              </div>
              <div>
                <span className="badge In">{x.status}</span>
                <p>{x.draft ? "Review draft" : "View timeline"}</p>
              </div>
            </button>
          ))
        )}
        <div className="flex gap-3 items-center">
          <Button
            variant="outline"
            disabled={page === 0}
            onClick={() => turn(page - 1)}
          >
            Previous
          </Button>
          {page + 1} / {Math.ceil(list.length / 10) || 1}
          <Button
            variant="outline"
            disabled={page * 10 + 10 >= list.length}
            onClick={() => turn(page + 1)}
          >
            Next
          </Button>
        </div>
      </section>
      {c && (
        <div className="grid lg:grid-cols-2 gap-4">
          <section className="card box space-y-4 min-w-0">
            <h2>
              {c.name} · {c.status}
            </h2>
            <p>
              {c.reason} · {c.inbox || stamp(c.due)}
            </p>
            {current && (
              <Button variant="outline" onClick={() => open(current)}>
                View conversation
              </Button>
            )}
            {active(c) && (
              <>
                {c.draft ? (
                  <Editor
                    key={key + c.draft.revision + String(!!c.approval)}
                    c={c}
                    act={act}
                  />
                ) : (
                  <Button
                    disabled={Date.parse(state.now) < Date.parse(c.due)}
                    onClick={() => act("generate")}
                  >
                    Generate follow-up
                  </Button>
                )}
                <div className="flex flex-wrap gap-2">
                  {["Snooze", "Cancel", "Escalate"].map((t) => (
                    <Button
                      key={t}
                      variant="outline"
                      onClick={() => act(t.toLowerCase())}
                    >
                      {t}
                    </Button>
                  ))}
                </div>
                <label>
                  Reschedule · device time
                  <input
                    type="datetime-local"
                    value={date}
                    onChange={(e) => when(e.target.value)}
                  />
                </label>
                <Button
                  variant="outline"
                  disabled={!date}
                  onClick={() =>
                    act("reschedule", new Date(date).toISOString())
                  }
                >
                  Reschedule
                </Button>
              </>
            )}
          </section>
          <section className="card box min-w-0">
            <h2>Engagement timeline</h2>
            {c.events
              .slice()
              .reverse()
              .map((e) => (
                <details
                  className="border-l-2 border-blue-200 px-4 my-4"
                  key={e.id}
                >
                  <summary>
                    {e.action} · {stamp(e.at)}
                  </summary>
                  <p>
                    {e.actor} · {e.status} · {e.reason}
                  </p>
                </details>
              ))}
          </section>
        </div>
      )}
    </div>
  );
}
