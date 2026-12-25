import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { request } from "./operations";

type Summary = {
  metrics: Record<string, [number, number]>;
  limits: Record<string, number>;
  blocked: string[];
  split: string;
  version: string;
  model: string;
  prompt: string;
  p95: number;
  seconds: number;
  benchmark: string;
  build: string;
  retrieval: { at: string };
  cost_usd: number;
  tokens: number;
};
type Entry = { id: string; created: string; summary: Summary };
type Case = {
  id: string;
  group: string;
  category: string;
  ms?: number;
  hold?: boolean;
  issues: string[];
  details: string[];
  citations: string[];
};
type Report = Entry & {
  cases: Case[];
  reviews: {
    item: string;
    decision: string;
    revision: number;
    created: string;
    actor: string;
  }[];
};
const label = (r: Entry) =>
  new Date(r.created).toLocaleString() +
  " · " +
  r.summary.split +
  " · " +
  r.id.slice(0, 6);
export function Benchmark() {
  const [history, list] = useState<Entry[]>([]),
    [run, show] = useState<Report>(),
    [baseline, compare] = useState<Report>(),
    [busy, setBusy] = useState(false),
    [error, warn] = useState(""),
    [split, choose] = useState("both"),
    [selected, pick] = useState(""),
    [filter, filterBy] = useState("Issues"),
    [query, search] = useState(""),
    [decision, vote] = useState("Needs expert review");
  useEffect(() => {
    let active = true;
    request("evaluations")
      .then(async (rows) => {
        const latest = rows.length
          ? await request("evaluations/" + rows[0].id)
          : undefined;
        if (active) {
          list(rows);
          show(latest);
        }
      })
      .catch((e) => {
        if (active) warn(String(e));
      });
    return () => {
      active = false;
    };
  }, []);
  async function action(task: () => Promise<void>) {
    setBusy(true);
    warn("");
    try {
      await task();
    } catch (e) {
      warn(String(e));
    } finally {
      setBusy(false);
    }
  }
  function select(r: Report) {
    show(r);
    pick("");
    compare(undefined);
    search("");
    filterBy("Issues");
  }
  const s = run?.summary;
  const prior = new Map(baseline?.cases.map((c) => [c.id, c]));
  function regression(c: Case) {
    return c.issues.some((k) => !prior.get(c.id)?.issues.includes(k));
  }
  const filtered =
    run?.cases.filter(
      (c) =>
        (filter === "All" ||
          (filter === "Issues"
            ? c.issues.length
            : filter === "Regressions"
              ? regression(c)
              : c.issues.includes(filter))) &&
        [c.id, c.category, c.group, ...c.details]
          .join(" ")
          .toLowerCase()
          .includes(query.toLowerCase()),
    ) ?? [];
  const current = filtered.find((c) => c.id === selected) ?? filtered[0];
  const votes = run?.reviews.filter((r) => r.item === current?.id) ?? [];
  return (
    <section className="card box min-w-0 space-y-4">
      <div className="flex flex-wrap justify-between gap-3">
        <div>
          <h2>Offline benchmark</h2>
          <p>Synthetic data · Simulated AI · No provider calls</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Benchmark sample"
            value={split}
            onChange={(e) => choose(e.target.value)}
          >
            <option value="both">All 400 inquiries</option>
            <option value="development">Development · 300</option>
            <option value="validation">Validation · 100</option>
          </select>
          <Button
            disabled={busy}
            onClick={() =>
              action(async () => {
                const r = await request("evaluations", { split });
                select(r);
                list(await request("evaluations"));
              })
            }
          >
            {busy ? "Working…" : "Run benchmark"}
          </Button>
        </div>
      </div>
      {error && (
        <p role="alert" className="text-red-700">
          {error}
        </p>
      )}
      {run && s ? (
        <>
          <div className="flex flex-wrap gap-2">
            <select
              className="max-w-full"
              disabled={busy}
              aria-label="Run history"
              value={run.id}
              onChange={(e) =>
                action(async () =>
                  select(await request("evaluations/" + e.target.value)),
                )
              }
            >
              {history.map((r) => (
                <option key={r.id} value={r.id}>
                  {label(r)}
                </option>
              ))}
            </select>
            <select
              className="max-w-full"
              disabled={busy}
              aria-label="Compare run"
              value={baseline?.id ?? ""}
              onChange={(e) =>
                action(async () =>
                  compare(
                    e.target.value
                      ? await request("evaluations/" + e.target.value)
                      : undefined,
                  ),
                )
              }
            >
              <option value="">Compare matching runs</option>
              {history
                .filter(
                  (r) =>
                    r.id !== run.id &&
                    r.summary.benchmark === s.benchmark &&
                    r.summary.split === s.split,
                )
                .map((r) => (
                  <option key={r.id} value={r.id}>
                    {label(r)}
                  </option>
                ))}
            </select>
            <Button
              variant="outline"
              onClick={() => {
                const a = document.createElement("a");
                a.href = URL.createObjectURL(
                  new Blob(
                    [
                      JSON.stringify(
                        {
                          ...run,
                          reviews: run.reviews.map((r) => ({
                            ...r,
                            actor: undefined,
                          })),
                          actor: undefined,
                        },
                        null,
                        2,
                      ),
                    ],
                    { type: "application/json" },
                  ),
                );
                a.download = "benchmark-" + run.id + ".json";
                a.click();
                setTimeout(() => URL.revokeObjectURL(a.href), 1000);
              }}
            >
              Export JSON
            </Button>
          </div>
          <div className="rounded-lg bg-slate-50 p-4 text-sm">
            <strong
              className={s.blocked.length ? "text-amber-800" : "text-green-800"}
            >
              {s.blocked.length
                ? "Gate blocked · " + s.blocked.join(", ")
                : "Offline thresholds met"}
            </strong>
            <p>
              {s.model} · Policy {s.version} · Prompt {s.prompt} · Build{" "}
              {s.build.slice(0, 8)} · Dataset {s.benchmark.slice(0, 8)}
            </p>
            <p>
              {s.seconds}s elapsed · Inquiry p95 {s.p95} ms · {s.tokens}{" "}
              provider tokens · ${s.cost_usd} spend
            </p>
            <p>
              Includes saved PostgreSQL retrieval checks from{" "}
              {new Date(s.retrieval.at).toLocaleString()}. No blind or live
              evaluation.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-6">
            {Object.entries(s.metrics).map(([k, [a, b]]) => {
              const prev = baseline?.summary.metrics[k];
              const delta =
                prev && prev[1] && b
                  ? Math.round(1000 * (a / b - prev[0] / prev[1])) / 10
                  : undefined;
              return (
                <div
                  key={k}
                  className="rounded-lg border p-2 text-xs break-words"
                >
                  <span className="text-slate-500">
                    {k.replaceAll("_", " ")}
                  </span>
                  <div className="mt-1 text-sm font-semibold">
                    {a} / {b}{" "}
                    {delta !== undefined && (
                      <small>
                        {delta > 0 ? "+" : ""}
                        {delta} pp
                      </small>
                    )}
                  </div>
                  {s.limits[k] && (
                    <small
                      className={
                        s.blocked.includes(k)
                          ? "text-amber-800"
                          : "text-green-700"
                      }
                    >
                      Target {Math.round(s.limits[k] * 100)}%
                    </small>
                  )}
                </div>
              );
            })}
          </div>
          <h2>Case review</h2>
          <div className="flex flex-wrap items-center gap-2">
            <input
              className="min-w-0 max-w-full"
              value={query}
              placeholder="Case ID, group or field"
              aria-label="Search cases"
              onChange={(e) => search(e.target.value)}
            />
            <select
              aria-label="Case filter"
              className="max-w-full"
              value={filter}
              onChange={(e) => filterBy(e.target.value)}
            >
              <option>Issues</option>
              <option>All</option>
              {baseline && <option>Regressions</option>}
              {Array.from(new Set(run.cases.flatMap((c) => c.issues))).map(
                (k) => (
                  <option key={k}>{k}</option>
                ),
              )}
            </select>
            <span>
              {filtered.length} of {run.cases.length} cases
            </span>
          </div>
          {current && (
            <div className="grid min-w-0 gap-4 md:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
              <div className="max-h-64 overflow-auto rounded-lg border">
                {filtered.map((c) => (
                  <button
                    key={c.id}
                    className={
                      "block w-full border-b p-2 text-left text-sm " +
                      (current.id === c.id ? "bg-blue-50 text-blue-800" : "")
                    }
                    onClick={() => pick(c.id)}
                  >
                    {c.id} · {c.category}
                  </button>
                ))}
              </div>
              <div className="min-w-0 space-y-2 break-words text-sm">
                <strong>
                  {current.id} · {current.group}
                </strong>
                <p>{current.issues.join(" / ") || "Checks passed"}</p>
                {current.ms !== undefined && (
                  <>
                    <p>{current.details.join(", ")}</p>
                    <p>
                      {current.hold ? "Manager hold" : "No hold"} · {current.ms}{" "}
                      ms · {current.citations.join(", ") || "No citations"}
                    </p>
                  </>
                )}
                {baseline && (
                  <p>
                    Comparison issues ·{" "}
                    {prior.get(current.id)?.issues.join(", ") || "None"}
                  </p>
                )}
                {votes.map((v) => (
                  <p key={v.revision}>
                    Review {v.revision} · {v.decision} ·{" "}
                    {new Date(v.created).toLocaleString()} · {v.actor}
                  </p>
                ))}
                <div className="flex flex-wrap gap-2">
                  <select
                    aria-label="Review decision"
                    value={decision}
                    onChange={(e) => vote(e.target.value)}
                  >
                    {[
                      "Needs expert review",
                      "Confirmed defect",
                      "Dispute label",
                      "Accepted behavior",
                    ].map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                  <Button
                    disabled={busy}
                    onClick={() =>
                      action(async () => {
                        pick(current.id);
                        show(
                          await request("evaluations/" + run.id, {
                            item: current.id,
                            revision: votes.length,
                            decision,
                          }),
                        );
                      })
                    }
                  >
                    Record review
                  </Button>
                </div>
                <p>Reviews preserve scores and safety holds.</p>
              </div>
            </div>
          )}
        </>
      ) : (
        <p>
          Run the offline suite to inspect policy agreement, evidence and
          response quality.
        </p>
      )}
    </section>
  );
}
