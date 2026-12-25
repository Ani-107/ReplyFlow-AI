"use client";
import Link from "next/link";
import { useState, useEffect, useRef } from "react";
import {
  LayoutDashboard,
  Inbox,
  Sparkles,
  CalendarClock,
  BookOpen,
  ChartNoAxesColumn,
  Settings,
  Search,
  Bell,
  PanelLeft,
  ChevronsUpDown,
  ChevronRight,
  Building2,
  FlaskConical,
  Menu,
  ArrowUpRight,
  Send,
  ShieldCheck,
} from "lucide-react";
import Follow from "./follow";
import { Queue } from "./operations";
import dynamic from "next/dynamic";
import { Admission, Guide, Snapshot } from "./demo";
const Benchmark = dynamic(() =>
  import("./evaluation").then((m) => m.Benchmark),
);
import { Library, Overview } from "./library";
import Dashboard from "./dashboard";
import AccountSettings, { manage } from "./account";
import Review from "./review";
import { Table, when, type Row, type Data } from "./shared";
import { Button } from "@/components/ui/button";

const pages = [
  "Dashboard",
  "Smart Inbox",
  "AI Review",
  "Follow-ups",
  "Knowledge Base",
  "Evaluation Center",
  "Settings",
  "Approval Queue",
  "Escalation Center",
];
const icons = [
  LayoutDashboard,
  Inbox,
  Sparkles,
  CalendarClock,
  BookOpen,
  ChartNoAxesColumn,
  Settings,
  BookOpen,
  CalendarClock,
];
const titles = [
  "",
  "Smart Inbox",
  "AI Review Workspace",
  "Follow-Up Center",
  "Knowledge Base",
  "Evaluation Center",
  "Settings & Integrations",
  "Approval Queue",
  "Escalation Center",
];
const desc = [
  "",
  "All customer conversations in one place.",
  "Check each draft before simulated approval.",
  "Plan synthetic customer contact. No emails are sent.",
  "Synthetic BrightNest policies, services and operating procedures.",
  "Local checks on synthetic inquiries and drafts.",
  "Manage your local demo workspace.",
  "Check decisions, evidence and policy requirements.",
  "Review holds, deadlines and manager assignments.",
];
export default function Page() {
  const [data, setData] = useState<Data>(),
    [page, setPage] = useState(0),
    [scope, setScope] = useState<number[] | null>(null),
    [id, setId] = useState(0),
    [query, setQuery] = useState(""),
    [kind, setKind] = useState(""),
    [status, setStatus] = useState(""),
    [menu, setMenu] = useState(false),
    [error, setError] = useState(""),
    [run, setRun] = useState(""),
    [busy, setBusy] = useState(false);
  const [enter, offer] = useState(false);
  const [position, turn] = useState(1);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => {
    fetch("/api/state", { cache: "no-store" })
      .then(async (r) => {
        const body = await r.json();
        if (!r.ok) {
          if (body.demo) offer(true);
          setError(body.detail ?? "Workspace unavailable");
          return;
        }
        return body;
      })
      .then((body) => {
        setData(body);
        if (
          body &&
          body.account?.role !== "EMPLOYEE" &&
          new URLSearchParams(window.location.search).get("view") ===
            "evaluation"
        )
          setPage(5);
      })
      .catch(() =>
        setError("Backend unavailable. Check the service and refresh."),
      );
    const shortcut = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        input.current?.focus();
      }
      if (e.key === "Escape") setMenu(false);
    };
    const timer = setInterval(
      () =>
        setData((old) =>
          old ? { ...old, now: new Date().toISOString() } : old,
        ),
      60000,
    );
    window.addEventListener("keydown", shortcut);
    return () => {
      clearInterval(timer);
      window.removeEventListener("keydown", shortcut);
    };
  }, []);
  if (enter) return <Admission />;
  if (!data)
    return (
      <section className="card box m-8">
        <p className="break-all">{error || "Opening workspace…"}</p>
        {error && (
          <Link className="link mt-4" href="/auth/logout">
            Sign out
          </Link>
        )}
      </section>
    );
  const account = data.account,
    employee = account?.role === "EMPLOYEE",
    label = account?.name ?? "Alex Morgan",
    avatar = label
      .split(" ")
      .map((w) => w[0])
      .join("")
      .slice(0, 2);
  const { rows, guide, now } = data;
  const pending = rows.filter((r) => ["In review", "New"].includes(r.status));
  const tasks = rows
    .filter((r) => r.due && (!scope || scope.includes(r.id)))
    .sort((a, b) => Date.parse(a.due) - Date.parse(b.due));
  const selected = rows.find((r) => r.id === id);
  function go(n: number, ids?: number[]) {
    setScope(ids ?? null);
    setPage(n);
    turn(1);
    setId(0);
    setMenu(false);
    setQuery("");
    setKind("");
    setStatus("");
    setError("");
    window.scrollTo(0, 0);
  }
  async function open(r: Row) {
    if (account) {
      try {
        const res = await fetch("/api/threads/" + r.id, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "open", version: r.version }),
        });
        if (!res.ok) throw new Error();
        const latest = await res.json();
        setData((old) =>
          old
            ? {
                ...old,
                rows: old.rows.map((x) => (x.id === latest.id ? latest : x)),
              }
            : old,
        );
      } catch {
        setError("Unable to open this inquiry. Check your access and refresh.");
        return;
      }
    }
    if (!page) setPage(1);
    setId(r.id);
    setError("");
    window.scrollTo(0, 0);
  }
  async function update(
    action: string,
    value = "",
    review?: { checks: string[]; note: string; category: string },
  ) {
    if (!selected || !data || busy) return;
    setBusy(true);
    setRun("");
    setError("");
    try {
      const res = await fetch("/api/threads/" + id, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action,
          value,
          version: selected.version,
          ...review,
        }),
      });
      const row = await res.json();
      if (!res.ok) {
        setError(
          typeof row.detail === "string"
            ? row.detail
            : "Check the entered value.",
        );
        return;
      }
      setData({
        ...data,
        now: new Date().toISOString(),
        rows: rows.map((r) => (r.id === id ? row : r)),
      });
    } catch {
      setError("Local API unavailable. Reload to confirm the latest state.");
    } finally {
      setBusy(false);
    }
  }
  const list = (page === 2 ? pending : rows).filter(
    (r) =>
      (!scope || scope.includes(r.id)) &&
      (!kind || r.kind === kind) &&
      (!status || r.status === status) &&
      [
        r.name,
        r.email,
        r.subject,
        r.body,
        r.kind,
        r.thread_id,
        r.customer_id,
        r.email_id,
        ...r.conversation_history.map((h) => h.body),
      ]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const pagesCount = Math.max(1, Math.ceil(list.length / 25)),
    currentPage = Math.min(position, pagesCount);
  const checks = [
    [
      "Unique customer messages",
      new Set(rows.map((r) => r.email_id)).size,
      rows.length,
    ],
    ["Classified inquiries", rows.filter((r) => r.kind).length, rows.length],
    [
      "Holds without active reminders",
      rows.filter((r) => r.hold && !r.due).length,
      rows.filter((r) => r.hold).length,
    ],
    [
      "Pending drafts using the original template",
      pending.filter((r) => !!guide[r.kind] && r.draft.includes(guide[r.kind]))
        .length,
      pending.length,
    ],
  ];
  return (
    <div className={menu ? "shell toggled" : "shell"}>
      {menu && (
        <button
          className="scrim"
          aria-label="Dismiss navigation"
          onClick={() => setMenu(false)}
        />
      )}
      <aside>
        <button className="brand" onClick={() => go(0)}>
          <span>
            <Send fill="white" />
          </span>
          ReplyFlow <em>AI</em>
        </button>
        <button className="org" onClick={() => go(6)}>
          <Building2 />
          <div>
            {account?.organization ?? "BrightNest"}
            <p>{account ? "Workspace" : "Cleaning Services"}</p>
          </div>
          <ChevronsUpDown />
        </button>
        <nav>
          {pages.map((name, i) => {
            if (employee && i === 5) return null;
            const Icon = icons[i];
            const count = [
              0,
              rows.filter((r) => r.status === "New").length,
              pending.length,
              tasks.length,
            ][i];
            return (
              <div key={name}>
                {(i === 0 || i === 4) && (
                  <label>{i ? "MANAGEMENT" : "WORKSPACE"}</label>
                )}
                <button
                  className={page === i ? "active" : ""}
                  onClick={() => go(i)}
                >
                  <Icon />
                  {name}
                  {!!count && i !== 3 && <small>{count}</small>}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="bottom">
          <div className="demo">
            <FlaskConical />
            {account ? "Supabase mode" : "Demo mode"}
            <p>
              Synthetic data ·{" "}
              {account?.ai_config?.mode === "live"
                ? account.ai_config.ready
                  ? "Live AI"
                  : "AI unavailable"
                : "Simulated AI"}
            </p>
          </div>
          <button onClick={() => go(6)} className="user">
            <span className="avatar av2">{avatar}</span>
            <div>
              {label}
              <p>
                {data.demo
                  ? "Demo visitor"
                  : (account?.role ?? "Administrator")}
              </p>
            </div>
            <ChevronRight />
          </button>
        </div>
      </aside>
      <main>
        <header>
          <button aria-label="Toggle navigation" onClick={() => setMenu(!menu)}>
            <PanelLeft className="desktop" />
            <Menu className="mobile" />
          </button>
          <strong>{pages[page]}</strong>
          <label className="search">
            <Search />
            <input
              placeholder="Search inquiries..."
              ref={input}
              value={query}
              onChange={(e) => {
                go(1);
                setQuery(e.target.value);
              }}
            />
            <kbd>Ctrl K</kbd>
          </label>
          <button
            className="bell"
            aria-label="Scheduled reminders"
            onClick={() => go(3)}
          >
            <Bell />
            {tasks.length > 0 && <i />}
          </button>
          <button
            className="avatar av1"
            aria-label="Profile settings"
            onClick={() => go(6)}
          >
            {avatar}
          </button>
        </header>
        <article>
          {data.demo && (
            <Guide
              visit={(n, thread) => {
                if (!thread || page !== n || selected?.id !== 1) {
                  go(n);
                  if (thread) setId(1);
                }
              }}
            />
          )}
          {error && (
            <button role="alert" className="error" onClick={() => setError("")}>
              {error} ×
            </button>
          )}
          {selected ? (
            <Review
              key={selected.id + "-" + selected.version}
              r={selected}
              account={account}
              guide={guide[selected.kind]}
              back={() => {
                setId(0);
                setError("");
              }}
              update={update}
              apply={(fresh) =>
                setData((old) =>
                  old
                    ? {
                        ...old,
                        rows: old.rows.map((x) =>
                          x.id === fresh.id && x.version < fresh.version
                            ? fresh
                            : x,
                        ),
                      }
                    : old,
                )
              }
            />
          ) : page === 0 ? (
            <Dashboard data={data} open={open} go={go} />
          ) : (
            <>
              <div className="heading">
                <div>
                  <h1>{titles[page]}</h1>
                  <p>{desc[page]}</p>
                </div>
                {page === 5 && (
                  <Button
                    onClick={async () => {
                      try {
                        if (account) await manage("evaluate");
                        {
                          const res = await fetch("/api/state");
                          if (!res.ok) throw new Error();
                          setData(await res.json());
                        }
                        setRun(new Date().toLocaleTimeString());
                      } catch {
                        setError("Could not record evaluation.");
                      }
                    }}
                  >
                    Run checks
                  </Button>
                )}
              </div>
              {scope && (
                <button
                  className="link mb-4"
                  onClick={() => {
                    turn(1);
                    setScope(null);
                  }}
                >
                  Dashboard selection · Clear filter ×
                </button>
              )}
              {(page === 1 || page === 2) && (
                <section className="card overflow-hidden">
                  <div className="sectionTitle flex-wrap gap-3">
                    <h2>{list.length} inquiries</h2>
                    <div className="flex gap-2 flex-wrap">
                      {[...Array(page === 1 ? 2 : 1)].map((_, i) => (
                        <select
                          aria-label={i ? "Status" : "Category"}
                          key={i}
                          value={i ? status : kind}
                          onChange={(e) => {
                            turn(1);
                            (i ? setStatus : setKind)(e.target.value);
                          }}
                        >
                          <option value="">
                            {i ? "All statuses" : "All categories"}
                          </option>
                          {Array.from(
                            new Set(rows.map((r) => (i ? r.status : r.kind))),
                          ).map((k) => (
                            <option key={k}>{k}</option>
                          ))}
                        </select>
                      ))}
                    </div>
                  </div>
                  <div className="flex gap-3 px-5 pb-3 items-center flex-wrap">
                    <p className="mr-auto">
                      Page {currentPage} of {pagesCount} · 25 per page
                    </p>
                    <Button
                      variant="outline"
                      disabled={currentPage === 1}
                      onClick={() => turn(currentPage - 1)}
                    >
                      Previous
                    </Button>
                    <Button
                      variant="outline"
                      disabled={currentPage === pagesCount}
                      onClick={() => turn(currentPage + 1)}
                    >
                      Next
                    </Button>
                  </div>
                  <Table
                    rows={list.slice((currentPage - 1) * 25, currentPage * 25)}
                    open={open}
                    now={now}
                  />
                </section>
              )}
              {page === 3 && <Follow rows={rows} open={open} />}
              {(page === 7 || page === 8) && (
                <Queue
                  key={page}
                  account={account}
                  rows={rows}
                  open={open}
                  demo={!!data.demo}
                  escalations={page === 8}
                />
              )}
              {page === 3 && <h2 className="mb-3">Staff reminders</h2>}
              {page === 3 && (
                <section className="card">
                  {!tasks.length && (
                    <p className="p-6">No scheduled reminders.</p>
                  )}
                  {tasks.map((r) => (
                    <button className="task" key={r.id} onClick={() => open(r)}>
                      <CalendarClock />
                      <div>
                        {r.name}
                        <p>{r.subject}</p>
                      </div>
                      <strong>
                        {Date.parse(r.due) < Date.parse(now)
                          ? "Overdue · "
                          : ""}
                        {when(r.due)}
                      </strong>
                      <ArrowUpRight />
                    </button>
                  ))}
                </section>
              )}
              {page === 4 && (
                <>
                  {data.demo && (
                    <p className="mb-3">
                      Read-only demo · Explore approved documents and test
                      retrieval.
                    </p>
                  )}
                  <Library
                    docs={data.documents}
                    editable={!employee && !data.demo}
                    guide={guide}
                    save={(doc) =>
                      setData({ ...data, documents: [doc, ...data.documents] })
                    }
                  />
                </>
              )}
              {page === 5 &&
                data.summary &&
                (data.demo ? <Snapshot /> : <Benchmark />)}
              {page === 5 && data.summary && <Overview data={data} />}
              {page === 5 && (
                <section className="card box">
                  <h2>Fixture checks</h2>
                  <p className="mt-2">
                    These counts describe the current inbox. Template matches do
                    not measure answer quality or approval.
                  </p>
                  {account?.runs.map((x, i) => (
                    <p key={i}>
                      {new Date(x.created_at).toLocaleString()} · {x.metric} ·{" "}
                      {x.passed}/{x.total}
                    </p>
                  ))}
                  <p className="my-3">
                    {run
                      ? "Last run at " + run
                      : "Run the checks to inspect the current inbox. No model quality scores are collected."}
                  </p>
                  {checks.map(([k, v, n]) => (
                    <div className="task" key={k}>
                      <ShieldCheck />
                      {k}
                      <strong>{run ? v + " / " + n : "Not run"}</strong>
                    </div>
                  ))}
                </section>
              )}
              {page === 6 && account && <AccountSettings account={account} />}
              {page === 6 && !account && (
                <div className="space-y-5">
                  <section className="card box">
                    <h2>BrightNest Cleaning Services</h2>
                    <p className="mt-3">
                      {data.demo
                        ? "Demo visitor · Temporary session"
                        : "Alex Morgan · Administrator · Local SQLite storage"}
                    </p>
                    <p className="mt-3">
                      Demo mode is locked. All customer messages are fictional.
                      Approvals only update your local records.
                    </p>
                  </section>
                  <section className="card box">
                    <h2>Integrations</h2>
                    {["Gmail", "OpenAI", "Supabase"].map((n) => (
                      <div key={n} className="task">
                        {n}
                        <strong>Disconnected</strong>
                      </div>
                    ))}
                  </section>
                </div>
              )}
            </>
          )}
        </article>
      </main>
    </div>
  );
}
