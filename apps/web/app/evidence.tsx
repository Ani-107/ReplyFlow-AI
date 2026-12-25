import { useState, useEffect } from "react";
import {
  BookOpenCheck,
  FlaskConical,
  Plus,
  Search,
  RefreshCw,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Doc } from "./shared";
type Source = {
  code: string;
  title: string;
  version: number;
  heading: string;
  excerpt: string;
  rank: number;
  chunk_id: string;
  section: string;
  effective: string;
  expires?: string;
  score: number;
};
type Result = {
  query: string;
  model: string;
  latency: number;
  tokens: number;
  answer: string;
  state: string;
  semantic: string[];
  keyword: string[];
  combined: string[];
  sources: Source[];
  citations: { chunk_id: string; claim: string }[];
  missing: string[];
};
type Indexed = Doc & {
  index_status: string;
  active: boolean;
  chunks: number;
  indexed: string;
  expires: string;
};
async function api(path: string, body?: unknown) {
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
        : "Check your input and permissions.",
    );
  return v;
}
function Reference({ x, claim }: { x: Source; claim?: string }) {
  const [full, read] = useState("");
  return (
    <details className="border-t border-slate-200 py-3">
      <summary className="cursor-pointer text-sm font-medium">
        {x.rank}. {x.title} · v{x.version} {claim ? " · Cited" : ""}
      </summary>
      <p className="mt-2">
        {x.code} · {x.section} / {x.heading} · {x.effective}{" "}
        {x.expires ? "to " + x.expires : ""} · RRF {x.score}
      </p>
      {claim && (
        <blockquote className="border-l-2 border-blue-400 pl-3 my-3">
          {claim}
        </blockquote>
      )}
      <div className="whitespace-pre-wrap text-sm my-2">
        {full || x.excerpt}
      </div>
      <button
        className="text-blue-700"
        onClick={async () => {
          try {
            const versions: Doc[] = await api("knowledge/documents/" + x.code);
            read(
              versions.find((d) => d.version === x.version)?.text ||
                "Version unavailable",
            );
          } catch {
            read("Unable to load source");
          }
        }}
      >
        Open source document
      </button>
    </details>
  );
}
function Evidence({ v, stage }: { v: Result; stage?: string }) {
  const state = stage || v.state;
  return (
    <div className="my-4 min-w-0 break-words">
      <div
        className={
          state === "Grounded"
            ? "rounded-lg bg-emerald-50 p-3 text-emerald-800"
            : "rounded-lg bg-amber-50 p-3 text-amber-900"
        }
      >
        <strong>{state}</strong>
        {state !== "Grounded" && (
          <div>
            Check evidence before approval.{" "}
            {state === "Outdated" ? "Regenerate using current policies." : ""}
          </div>
        )}
        {v.missing.length > 0 && (
          <div>Missing support · {v.missing.join(", ")}</div>
        )}
      </div>
      <p className="my-3">
        {v.citations.length} citations · {v.latency} ms · {v.tokens} embedding
        tokens · {v.model}
      </p>
      {v.sources.map((x) => (
        <Reference
          key={x.chunk_id}
          x={x}
          claim={v.citations.find((c) => c.chunk_id === x.chunk_id)?.claim}
        />
      ))}
    </div>
  );
}
export function Sources({ email, edited }: { email: string; edited: boolean }) {
  const [data, set] = useState<{ evidence?: Result; state: string }>();
  useEffect(() => {
    const load = () =>
      api("rag/citations/" + email)
        .then(set)
        .catch(() => set({ state: "Unable to verify evidence" }));
    void load();
    window.addEventListener("focus", load);
    return () => window.removeEventListener("focus", load);
  }, [email]);
  return (
    <div className="mt-5 border-t border-slate-200 pt-4">
      <h2>
        <BookOpenCheck />
        Knowledge Sources
      </h2>
      {data?.evidence ? (
        <Evidence
          v={data.evidence}
          stage={edited ? "Edited · verify changes" : data.state}
        />
      ) : (
        <p>
          {data?.state || "Generate a draft to inspect supporting sources."}
        </p>
      )}
    </div>
  );
}
export function Tools({
  editable,
  doc,
  latest,
  refresh,
}: {
  editable: boolean;
  doc?: Doc;
  latest: boolean;
  refresh: (id?: string) => Promise<void>;
}) {
  const [tab, open] = useState(""),
    [q, ask] = useState("What are the cancellation fees?"),
    [v, set] = useState<Result>(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [title, name] = useState(""),
    [section, category] = useState("Services"),
    [text, write] = useState(""),
    [effective, date] = useState(new Date().toISOString().slice(0, 10)),
    [expires, end] = useState("");
  const d = doc as Indexed | undefined;
  async function run(fn: () => Promise<void>) {
    wait(true);
    fail("");
    try {
      await fn();
    } catch (e) {
      fail(e instanceof Error ? e.message : "Request failed");
    } finally {
      wait(false);
    }
  }
  function action(action: string) {
    void run(async () => {
      const result = await api("knowledge/ingest", {
        action,
        code: action === "reindex" ? "" : d?.id,
        version: d?.version,
        title,
        section,
        text,
        effective: effective || null,
        expires: expires || null,
      });
      await refresh(result.id || d?.id);
      open("");
      write("");
      name("");
      set(undefined);
    });
  }
  return (
    <section className="card box mb-5">
      <div className="flex flex-wrap gap-3 items-center">
        <Button
          variant={tab === "test" ? "default" : "outline"}
          onClick={() => open(tab === "test" ? "" : "test")}
        >
          <FlaskConical />
          Retrieval playground
        </Button>
        {editable && (
          <>
            <Button
              variant="outline"
              onClick={() => open(tab === "new" ? "" : "new")}
            >
              <Plus />
              Create or upload
            </Button>
            <Button
              variant="outline"
              disabled={busy}
              onClick={() => action("reindex")}
            >
              <RefreshCw />
              Re-index library
            </Button>
          </>
        )}
        {busy && <span>Processing…</span>}
      </div>
      {error && (
        <p role="alert" className="mt-3 text-red-700">
          Failed · {error}
        </p>
      )}
      {tab === "test" ? (
        <div className="mt-5">
          <form
            className="flex gap-2 flex-wrap"
            onSubmit={(e) => {
              e.preventDefault();
              void run(async () =>
                set(await api("rag/retrieve", { question: q })),
              );
            }}
          >
            <input
              className="flex-1 min-w-0"
              aria-label="Sample question"
              value={q}
              onChange={(e) => {
                ask(e.target.value);
                set(undefined);
              }}
            />
            <Button disabled={busy}>
              <Search />
              Search evidence
            </Button>
          </form>
          {v && (
            <div className="grid md:grid-cols-2 gap-6 mt-5">
              <div className="min-w-0 break-words">
                <h2>Draft answer</h2>
                <div className="my-3 bg-blue-50 rounded-lg p-4">{v.answer}</div>
                <p>Deterministic rendering · 0 generation tokens</p>
                <p className="mt-3">Focused query</p>
                <strong>{v.query}</strong>
                {(["semantic", "keyword", "combined"] as const).map((k) => (
                  <div key={k} className="mt-4">
                    <strong className="capitalize">{k}</strong>
                    <p>{v[k].join(" · ") || "No matches"}</p>
                  </div>
                ))}
              </div>
              <Evidence v={v} />
            </div>
          )}
        </div>
      ) : tab === "new" ? (
        <div className="grid gap-3 mt-5">
          <input
            aria-label="Title"
            placeholder="Document title"
            value={title}
            onChange={(e) => name(e.target.value)}
          />
          <label>
            Category
            <input value={section} onChange={(e) => category(e.target.value)} />
          </label>
          <label>
            Upload document · Synthetic only
            <input
              type="file"
              accept=".txt,.md,.json,.docx,.pdf"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file)
                  void run(async () => {
                    if (file.size > 1000000) throw Error("Maximum 1 MB");
                    const data = await new Promise<string>((ok, no) => {
                      const r = new FileReader();
                      r.onload = () => ok(String(r.result).split(",")[1]);
                      r.onerror = no;
                      r.readAsDataURL(file);
                    });
                    write(
                      (await api("knowledge/upload", { name: file.name, data }))
                        .text,
                    );
                    name(file.name);
                  });
              }}
            />
          </label>
          <textarea
            className="min-h-40"
            aria-label="Preview text"
            value={text}
            onChange={(e) => write(e.target.value)}
          />
          <Button
            disabled={busy || !text.trim() || !title.trim()}
            onClick={() => action("create")}
          >
            Create draft
          </Button>
        </div>
      ) : (
        d && (
          <div className="flex flex-wrap gap-3 mt-4 items-center text-sm">
            <strong>
              {d.id} · {d.index_status || d.state}
            </strong>
            <span>
              {d.chunks || 0} {d.chunks===1?"chunk":"chunks"} ·{" "}
              {d.indexed
                ? "Last indexed " + new Date(d.indexed).toLocaleString()
                : "Not indexed"}{" "}
              {d.expires ? "· Expires " + d.expires : ""}{" "}
              {d.active ? "· Active" : ""}
            </span>
            {editable && latest && d.index_status !== "Archived" && (
              <>
                {d.index_status === "Draft" && (
                  <Button disabled={busy} onClick={() => action("submit")}>
                    Submit for approval
                  </Button>
                )}
                {d.index_status === "Pending approval" && (
                  <>
                    <label>
                      Effective
                      <input
                        type="date"
                        value={effective}
                        onChange={(e) => date(e.target.value)}
                      />
                    </label>
                    <label>
                      Expires
                      <input
                        type="date"
                        value={expires}
                        onChange={(e) => end(e.target.value)}
                      />
                    </label>
                    <Button disabled={busy} onClick={() => action("approve")}>
                      Approve version
                    </Button>
                  </>
                )}
                <button
                  className="text-red-700 ml-auto"
                  disabled={busy}
                  onClick={() => {
                    if (confirm("Archive all versions of " + d.title + "?"))
                      action("archive");
                  }}
                >
                  Archive
                </button>
              </>
            )}
          </div>
        )
      )}
    </section>
  );
}
