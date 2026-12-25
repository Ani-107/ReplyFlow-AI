import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import type { Row, Account, Update } from "./shared";
import { ShieldCheck } from "lucide-react";
export async function request(path: string, body?: unknown) {
  const r = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : { cache: "no-store" },
  );
  const v = await r.json();
  if (!r.ok)
    throw Error(
      typeof v.detail === "string"
        ? v.detail
        : "Check the fields and permissions.",
    );
  return v;
}
export function Metrics({
  values,
}: {
  values: Record<string, string | number>;
}) {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 my-4">
      {Object.entries(values).map(([k, v]) => (
        <div key={k} className="card p-4 min-w-0 break-words">
          <p>{k}</p>
          <strong className="text-lg">{v}</strong>
        </div>
      ))}
    </div>
  );
}
type Finding = {
  rule: string;
  description: string;
  severity: string;
  affected: string;
  correction: string;
};
type Entry = {
  id: string;
  actor: string;
  role: string;
  action: string;
  at: string;
  note: string;
  body: string;
  revision: number;
  feedback: string;
  previous: string;
  state: string;
  thread: string;
};
type Detail = {
  version: number;
  state: string;
  stale: boolean;
  original: string;
  history: Entry[];
  categories: string[];
  assessment: {
    risk: string;
    reasons: string[];
    reviewer: string;
    checks: string[];
    blocked: boolean;
    findings: Finding[];
  };
};
export function useReview(r: Row) {
  const [detail, set] = useState<Detail>(),
    [checks, tick] = useState<string[]>([]),
    [note, write] = useState(""),
    [category, pick] = useState("Other");
  useEffect(() => {
    let active = true;
    request("reviews/" + r.email_id)
      .then((v) => {
        if (active) set(v);
      })
      .catch(() => {
        if (active) set(undefined);
      });
    return () => {
      active = false;
    };
  }, [r.email_id, r.version]);
  return { detail, checks, tick, note, write, category, pick };
}
export function Decision({
  r,
  review,
  update,
  account,
}: {
  r: Row;
  review: ReturnType<typeof useReview>;
  update: Update;
  account?: Account;
}) {
  const { detail: v, checks, tick, note, write, category, pick } = review;
  const [rev, choose] = useState(0);
  if (!v) return <p>Waiting for validation…</p>;
  const a = v.assessment,
    prior = v.history.find((x) => x.revision === rev);
  const original =
    prior?.body ||
    v.history
      .slice()
      .reverse()
      .find((x) => x.action === "generate-draft" || x.action === "regenerate")
      ?.body ||
    v.original;
  const managers = account
    ? account.members
        .filter((m) => m.role === "MANAGER" && m.active)
        .map((m) => [m.user_id, m.name])
    : [
        ["Sam Ortiz", "Sam Ortiz"],
        ["Robin West", "Robin West"],
      ];
  return (
    <div className="space-y-3 mt-4 border-t border-slate-200 pt-4">
      <h2>
        <ShieldCheck />
        Review controls
      </h2>
      <div className="flex flex-wrap gap-2">
        <span className="badge In">{a.risk} risk</span>
        <span>
          v{r.version} · {a.reviewer}
        </span>
      </div>
      <p>
        {a.reasons.join(" · ")} · {v.state.replaceAll("_", " ")}
      </p>
      {v.stale && (
        <div role="alert">
          Approval expired or outdated.{" "}
          <Button onClick={() => update("invalidate")}>
            Invalidate approval
          </Button>
        </div>
      )}
      {a.findings.map((x) => (
        <div
          key={x.rule}
          className={
            x.severity === "INFO"
              ? "bg-emerald-50 text-emerald-800 rounded-lg p-3 text-sm"
              : "bg-amber-50 text-amber-900 rounded-lg p-3 text-sm"
          }
        >
          {x.severity} · {x.rule}
          <br />
          {x.description} {x.affected}
          <br />
          {x.severity !== "INFO" && x.correction}
        </div>
      ))}
      {!r.approved && (
        <fieldset className="space-y-2" aria-label="Approval checklist">
          {a.checks.map((c) => (
            <label className="flex items-start gap-2 text-sm" key={c}>
              <input
                style={{ width: 16, height: 16, flexShrink: 0 }}
                type="checkbox"
                checked={checks.includes(c)}
                onChange={(e) =>
                  tick(
                    e.target.checked
                      ? [...checks, c]
                      : checks.filter((x) => x !== c),
                  )
                }
              />
              {c}
            </label>
          ))}
        </fieldset>
      )}
      <details>
        <summary>Reviewer notes and feedback</summary>
        <select
          aria-label="Feedback category"
          value={category}
          onChange={(e) => pick(e.target.value)}
        >
          {v.categories.map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        <textarea
          placeholder="Internal note or edit reason"
          value={note}
          onChange={(e) => write(e.target.value)}
        />
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={() => update("note")}>
            Add note
          </Button>
          <Button variant="outline" onClick={() => update("feedback")}>
            Submit feedback
          </Button>
          {r.hold && account?.role !== "EMPLOYEE" && (
            <>
              <select
                aria-label="Assign manager"
                value=""
                onChange={(e) => update("assign-manager", e.target.value)}
              >
                <option value="">Assign manager</option>
                {managers.map(([k, n]) => (
                  <option key={k} value={k}>
                    {n}
                  </option>
                ))}
              </select>
              <Button onClick={() => update("return")}>
                Return for correction
              </Button>
              <Button onClick={() => update("resolve")}>
                Resolve escalation
              </Button>
            </>
          )}
        </div>
      </details>
      <details>
        <summary>Compare changes · {v.history.length} review events</summary>
        <select
          aria-label="Previous version"
          value={rev}
          onChange={(e) => choose(Number(e.target.value))}
        >
          <option value={0}>Original draft</option>
          {v.history.map((x) => (
            <option key={x.id} value={x.revision}>
              v{x.revision} · {x.action}
            </option>
          ))}
        </select>
        <div className="grid grid-cols-2 gap-3 text-xs break-words whitespace-pre-wrap my-3">
          <div>{original}</div>
          <div>
            {r.draft
              .split(" ")
              .map((x, i) =>
                original.split(" ")[i] === x ? (
                  x + " "
                ) : (
                  <mark key={i}>{x} </mark>
                ),
              )}
          </div>
        </div>
        {prior && (
          <Button onClick={() => update("restore", String(rev))}>
            Restore as new version
          </Button>
        )}
        {v.history
          .slice()
          .reverse()
          .map((x) => (
            <div className="my-3 text-sm break-words" key={x.id}>
              <strong>
                {x.action} · v{x.revision}
              </strong>
              <p>
                {x.actor} · {new Date(x.at).toLocaleString()}
              </p>
              {x.note} {x.feedback}
            </div>
          ))}
      </details>
      <Button variant="outline" onClick={() => update("validate")}>
        Revalidate response
      </Button>
    </div>
  );
}
type Item = {
  id: string;
  state: string;
  risk: string;
  manager: string;
  reason: string;
  priority: string;
  at: string;
  deadline: string;
  overdue: boolean;
  escalation: boolean;
  resolved: boolean;
};
type Config = {
  deadline: number;
  expiry: number;
  manager_pricing: boolean;
  extra: string;
};
type Summary = {
  items: Item[];
  metrics: Record<string, string>;
  policy: Config;
  export: unknown[];
  audit: Entry[];
};
export function Queue({
  rows,
  open,
  account,
  demo,
  escalations,
}: {
  rows: Row[];
  open: (r: Row) => void;
  account?: Account;
  demo: boolean;
  escalations: boolean;
}) {
  const [now] = useState(() => Date.now());
  const [data, set] = useState<Summary>(),
    [tab, select] = useState("All Reviews"),
    [search, find] = useState(""),
    [page, turn] = useState(0),
    [error, fail] = useState(""),
    [sort, order] = useState("Newest"),
    [filters, filter] = useState<Record<string, string>>({});
  useEffect(() => {
    request("reviews")
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  if (!data) return <p>{error || "Loading reviews…"}</p>;
  const items = data.items.flatMap((i) => {
    const r = rows.find((x) => x.email_id === i.id);
    return r && (!escalations || i.escalation)
      ? [{ ...i, r, employee: r.assigned || "Demo reviewer", category: r.kind }]
      : [];
  });
  const tabs = [
    "My Reviews",
    "Pending Approval",
    "Awaiting Manager",
    "Needs Correction",
    "Validation Failed",
    "Approved",
    "Rejected",
    "All Reviews",
  ];
  const stages = [
    "",
    "AWAITING_EMPLOYEE_REVIEW",
    "AWAITING_MANAGER_REVIEW",
    "EDIT_REQUESTED",
    "VALIDATION_FAILED",
    "APPROVED",
    "REJECTED",
    "",
  ];
  const fields = [
    "risk",
    "priority",
    "category",
    "employee",
    "manager",
    "state",
  ] as const;
  const list = items
    .filter(
      (i) =>
        (tab !== "My Reviews" ||
          !account ||
          i.employee === account.user ||
          i.manager === account.user) &&
        (!stages[tabs.indexOf(tab)] || stages[tabs.indexOf(tab)] === i.state) &&
        fields.every((k) => !filters[k] || filters[k] === i[k]) &&
        (!filters.from || i.at.slice(0, 10) >= filters.from) &&
        (!filters.to || i.at.slice(0, 10) <= filters.to) &&
        [i.r.name, i.id, i.reason]
          .join(" ")
          .toLowerCase()
          .includes(search.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "Customer"
        ? a.r.name.localeCompare(b.r.name)
        : sort === "Deadline"
          ? a.deadline.localeCompare(b.deadline)
          : b.at.localeCompare(a.at),
    );
  const p = data.policy;
  return (
    <div className="space-y-4 min-w-0">
      <details className="card box">
        <summary>Human Review Analytics · Synthetic</summary>
        <Metrics values={data.metrics} />
        <a
          className="text-blue-700"
          download="anonymous-feedback.json"
          href={
            "data:application/json;charset=utf-8," +
            encodeURIComponent(JSON.stringify(data.export))
          }
        >
          Export anonymous feedback
        </a>
      </details>
      {account?.role !== "EMPLOYEE" && (
        <details className="card box">
          <summary>Audit trail and policy</summary>
          {demo && <p>Review policy is read-only in the demo.</p>}
          {!demo && (!account || account.role === "ADMIN") && (
            <form
              className="flex flex-wrap gap-3 my-3"
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await request("reviews/settings", p);
                  set(await request("reviews"));
                  fail("Policy updated");
                } catch (e) {
                  fail(String(e));
                }
              }}
            >
              {(["deadline", "expiry"] as const).map((k) => (
                <label key={k}>
                  {k} hours
                  <input
                    type="number"
                    min={1}
                    max={720}
                    value={p[k]}
                    onChange={(e) =>
                      set({ ...data, policy: { ...p, [k]: +e.target.value } })
                    }
                  />
                </label>
              ))}
              <input
                placeholder="Extra required check"
                value={p.extra}
                onChange={(e) =>
                  set({ ...data, policy: { ...p, extra: e.target.value } })
                }
              />
              <label>
                <input
                  type="checkbox"
                  style={{ width: 16, height: 16 }}
                  checked={p.manager_pricing}
                  onChange={(e) =>
                    set({
                      ...data,
                      policy: { ...p, manager_pricing: e.target.checked },
                    })
                  }
                />{" "}
                Manager for pricing
              </label>
              <Button>Save review policy</Button>
            </form>
          )}
          {data.audit
            .slice()
            .sort((a, b) => b.at.localeCompare(a.at))
            .map((x) => (
              <p key={x.id}>
                {x.thread} · {x.role} · {x.action} · v{x.revision} ·{" "}
                {new Date(x.at).toLocaleString()}
              </p>
            ))}
        </details>
      )}
      {error && <p role="alert">{error}</p>}
      <div className="flex flex-wrap gap-2">
        {tabs.map((t) => (
          <Button
            key={t}
            variant={tab === t ? "default" : "outline"}
            onClick={() => {
              select(t);
              turn(0);
            }}
          >
            {t}
          </Button>
        ))}
      </div>
      <section className="card box">
        <div className="grid sm:grid-cols-3 lg:grid-cols-5 gap-2">
          <input
            placeholder="Search reviews"
            value={search}
            onChange={(e) => {
              find(e.target.value);
              turn(0);
            }}
          />
          {fields.map((k) => (
            <select
              aria-label={k}
              key={k}
              value={filters[k] || ""}
              onChange={(e) => {
                filter({ ...filters, [k]: e.target.value });
                turn(0);
              }}
            >
              <option value="">Any {k}</option>
              {[...new Set(items.map((i) => i[k]).filter(Boolean))].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          ))}
          {["from", "to"].map((k) => (
            <input
              key={k}
              type="date"
              aria-label={k}
              onChange={(e) => {
                filter({ ...filters, [k]: e.target.value });
                turn(0);
              }}
            />
          ))}
          <select aria-label="Sort" onChange={(e) => order(e.target.value)}>
            <option>Newest</option>
            <option>Customer</option>
            <option>Deadline</option>
          </select>
        </div>
        {list.slice(page * 15, page * 15 + 15).map((i) => (
          <button
            className="task flex-wrap text-left"
            key={i.id}
            onClick={() => open(i.r)}
          >
            <div className="flex-1 min-w-40">
              <strong>{i.r.name}</strong>
              <p>
                {i.category} · {i.r.email_id} · {i.r.subject}
              </p>
            </div>
            <div className="flex-1 min-w-40">
              {i.resolved ? "Resolved" : i.state.replaceAll("_", " ")}
              <p>
                {i.risk} risk · {i.reason}
              </p>
            </div>
            <div className="min-w-40 break-words">
              {i.manager || "Unassigned"}
              <p>
                {new Date(i.at).toLocaleDateString()} ·{" "}
                {Math.max(0, Math.floor((now - Date.parse(i.at)) / 36e5))}h
              </p>
              <p className={i.overdue ? "text-red-700" : ""}>
                {i.overdue ? "Overdue" : "Due"} ·{" "}
                {new Date(i.deadline).toLocaleString()}
              </p>
            </div>
          </button>
        ))}
        <div className="flex items-center gap-3 mt-4">
          {list.length} reviews
          <Button
            disabled={!page}
            variant="outline"
            onClick={() => turn(page - 1)}
          >
            Previous
          </Button>
          <Button
            disabled={(page + 1) * 15 >= list.length}
            onClick={() => turn(page + 1)}
          >
            Next
          </Button>
        </div>
      </section>
    </div>
  );
}
