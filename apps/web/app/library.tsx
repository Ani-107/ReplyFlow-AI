import { Tools } from "./evidence";
import { useState, useEffect } from "react";
import { BookOpen, FilePenLine, History, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { type Doc, type Data, when } from "./shared";

export function Library({
  docs: initial,
  editable,
  save,
  guide,
}: {
  docs: Doc[];
  editable: boolean;
  save: (doc: Doc) => void;
  guide: Record<string, string>;
}) {
  const [q, find] = useState(""),
    [key, select] = useState("BN-01"),
    [version, choose] = useState(0),
    [text, setText] = useState<string | null>(null),
    [error, fail] = useState(""),
    [busy, setBusy] = useState(false);
  const [docs, update] = useState(initial);
  async function refresh(id?: string) {
    const response = await fetch("/api/knowledge/documents");
    if (!response.ok) throw Error("Cannot load index");
    update(await response.json());
    if (id) {
      find("");
      open(id);
    }
  }
  useEffect(() => {
    let active = true;
    fetch("/api/knowledge/documents")
      .then((x) => (x.ok ? x.json() : Promise.reject()))
      .then((v) => {
        if (active) update(v);
      })
      .catch(() => fail("Index unavailable"));
    return () => {
      active = false;
    };
  }, [initial]);
  const list = docs
    .filter((d, i) => docs.findIndex((x) => x.id === d.id) === i)
    .filter((d) =>
      docs.some(
        (x) =>
          x.id === d.id &&
          [x.id, x.title, x.section, x.text]
            .join(" ")
            .toLowerCase()
            .includes(q.toLowerCase()),
      ),
    );
  const current = list.find((d) => d.id === key) ?? list[0];
  const revisions = docs
    .filter((d) => d.id === current?.id)
    .sort((a, b) => b.version - a.version);
  const latest = revisions[0];
  const doc = revisions.find((d) => d.version === version) ?? latest;
  function open(id: string, n = 0) {
    select(id);
    choose(n);
    fail("");
  }
  async function submit() {
    if (!text?.trim() || busy) return;
    setBusy(true);
    try {
      const res = await fetch("/api/knowledge/" + latest.id, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ version: latest.version, text }),
      });
      const result = await res.json();
      if (!res.ok) {
        fail(
          typeof result.detail === "string"
            ? result.detail
            : "Check your document text.",
        );
        return;
      }
      save(result);
      update([result, ...docs]);
      setText(null);
      find("");
      open(latest.id);
    } catch {
      fail("Unable to save. Check the local server.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      {text === null && (
        <Tools
          editable={editable}
          doc={doc}
          latest={doc === latest}
          refresh={refresh}
        />
      )}
      <div className="kb">
        <section className="card kbnav">
          <label className="search">
            <Search />
            <input
              disabled={text !== null}
              aria-label="Search documents"
              placeholder="Search documents"
              value={q}
              onChange={(e) => {
                find(e.target.value);
                choose(0);
              }}
            />
          </label>
          <div>
            {list.map((d) => (
              <button
                key={d.id}
                disabled={text !== null}
                aria-pressed={current?.id === d.id}
                onClick={() => open(d.id)}
              >
                <BookOpen />
                <div>
                  {d.title}
                  <p>
                    {d.id} · {d.section}
                    {d.state === "Draft"
                      ? " · Draft"
                      : ""}
                  </p>
                </div>
              </button>
            ))}
          </div>
        </section>
        {doc ? (
          <section className="card box min-w-0">
            <div className="flex items-center gap-2 flex-wrap justify-between">
              <span
                className={
                  "badge " + (doc.state === "Approved" ? "Approved" : "In")
                }
              >
                {doc.state}
              </span>
              {editable && text === null && doc === latest && (
                <Button variant="outline" onClick={() => setText(doc.text)}>
                  <FilePenLine />
                  Edit document
                </Button>
              )}
            </div>
            <h2 className="mt-5 text-xl">{doc.title}</h2>
            <p className="mt-2">
              {doc.id} · Version {doc.version} · {doc.author}
            </p>
            <p>
              {doc.effective
                ? "Effective " + doc.effective
                : "Draft saved " + when(doc.created!) + " · Not effective"}
            </p>
            {text === null ? (
              <div className="whitespace-pre-wrap break-words my-6 leading-6">
                {doc.text}
              </div>
            ) : (
              <>
                <textarea
                  className="min-h-96"
                  aria-label="Document text"
                  maxLength={12000}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                />
                <p>
                  Drafts do not change approved guidance or evaluation
                  references.
                </p>
                <div className="flex gap-3 mt-4">
                  <Button
                    onClick={submit}
                    disabled={
                      busy || !text.trim() || text.trim() === latest.text
                    }
                  >
                    Save draft
                  </Button>
                  <Button
                    variant="outline"
                    disabled={busy}
                    onClick={() => {
                      setText(null);
                      fail("");
                    }}
                  >
                    Cancel
                  </Button>
                </div>
                {error && <p role="alert">{error}</p>}
              </>
            )}
            <div className="border-t border-slate-200 mt-7 pt-5">
              <h2>
                <History />
                Version history
              </h2>
              {revisions.map((d) => (
                <button
                  className="task"
                  key={d.version}
                  disabled={text !== null}
                  onClick={() => open(d.id, d.version)}
                >
                  Version {d.version} · {d.state}
                  <strong>{d.effective ?? when(d.created!)}</strong>
                </button>
              ))}
            </div>
          </section>
        ) : (
          <p>No documents match your search.</p>
        )}
      </div>
      <details className="card box mt-5">
        <summary>Approved reply templates</summary>
        {Object.entries(guide).map(([k, v]) => (
          <div key={k} className="mt-4">
            <strong>{k}</strong>
            <p>{v}</p>
          </div>
        ))}
      </details>
    </>
  );
}
export function Overview({ data }: { data: Data }) {
  const { summary, rows } = data;
  return (
    <section className="card box mb-5">
      <h2>Synthetic dataset · {summary.primary} primary emails</h2>
      <p className="mt-2">
        {new Set(rows.map((r) => r.customer_id)).size} customers ·{" "}
        {new Set(rows.map((r) => r.thread_id)).size} threads ·{" "}
        {rows.filter((r) => r.conversation_history.length).length} with prior
        messages
      </p>
      <div className="flex gap-1 my-5">
        {Object.entries(summary.splits).map(([k, n], i) => (
          <div key={k} style={{ flex: n }}>
            <div
              className="h-2 rounded-sm mb-2"
              style={{ background: ["#3478f6", "#8259eb", "#16b6a4"][i] }}
            />
            <span className="text-xs capitalize">
              {k} · {n}
            </span>
          </div>
        ))}
      </div>
      <details>
        <summary>Source distribution · 11 categories</summary>
        <p className="mt-3">
          Aggregate dataset counts only. Inbox categories are independent
          simulated predictions.
        </p>
        <div className="review mt-4">
          {Object.entries(summary.categories).map(([k, n]) => (
            <div key={k} className="flex items-center gap-3">
              <span className="w-36">{k}</span>
              <div className="flex-1 bg-slate-100 rounded">
                <div
                  className="h-2 bg-blue-500 rounded"
                  style={{
                    width:
                      (n / Math.max(...Object.values(summary.categories))) *
                        100 +
                      "%",
                  }}
                />
              </div>
              {n}
            </div>
          ))}
        </div>
      </details>
    </section>
  );
}
