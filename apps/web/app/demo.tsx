import { useEffect, useState } from "react";
import { request } from "./operations";
import { Button } from "@/components/ui/button";

export function Admission({ reset = false }: { reset?: boolean }) {
  const [error, set] = useState("");
  const [wait, pending] = useState(false);
  const button = (
    <Button
      disabled={wait}
      onClick={async () => {
        pending(true);
        try {
          await request("demo/" + (reset ? "reset" : "enter"), {});
          window.location.reload();
        } catch (e) {
          set(String(e));
          pending(false);
        }
      }}
    >
      {wait ? "Preparing…" : reset ? "Reset Demo" : "Enter Demo"}
    </Button>
  );
  if (reset)
    return (
      <>
        {button}
        {error && <small role="alert">{error} · Refresh to re-enter</small>}
      </>
    );
  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 p-6">
      <section className="max-w-lg rounded-2xl bg-white p-9 shadow-xl">
        <strong className="text-blue-600">ReplyFlow AI</strong>
        <h1 className="my-6 text-3xl font-semibold">
          Inside BrightNest Cleaning Services
        </h1>
        <p>
          Explore 500 fictional inquiries, review AI drafts and try a follow-up
          in your own temporary workspace.
        </p>
        <p className="my-5">
          Simulated AI and delivery. Use fictional details only. Sessions expire
          automatically.
        </p>
        {button}
        {error && <p role="alert">{error}</p>}
      </section>
    </main>
  );
}
const steps = [
  "Open Olivia’s inquiry in Smart Inbox. Check the customer’s words before reviewing a draft.",
  "Choose Analyze to see simulated intent, priority and missing property details.",
  "Review the approved knowledge sources. Check the pricing rules before discussing a quote.",
  "Generate a simulated draft. Read its citations and check the requested details.",
  "Inspect the guardrail findings. Escalate if scope or customer safety is uncertain.",
  "Edit the draft or verify each review item and approve it. Approval never sends email.",
  "In the simulation playground, select Simulate outgoing quotation. This starts a separate fictional timeline.",
  "Advance the simulation clock by seven days to reach the next contact window.",
  "Process jobs and inspect the follow-up draft. Verify each item before simulated approval and delivery.",
  "Choose Simulate customer reply. Confirm that the remaining reminders are cancelled.",
  "Review the saved evaluation results. Compare safety checks with wording quality.",
];
export function Guide({
  visit,
}: {
  visit: (page: number, thread: boolean) => void;
}) {
  const [i, set] = useState(-1);
  function jump(n: number) {
    set(n);
    if (n >= 0 && n < steps.length) visit(n < 6 ? 1 : n < 10 ? 3 : 5, n < 6);
  }
  return (
    <section className="sticky top-0 z-20 mb-4 rounded-xl border border-blue-200 bg-blue-50 p-3 text-sm text-slate-900 shadow-sm">
      <div className="flex flex-wrap items-center gap-2">
        <b className="mr-auto">
          Demo environment — Synthetic data. No real emails will be sent.
        </b>
        <span>Simulated AI</span>
        <Button variant="outline" onClick={() => jump(0)}>
          {i < 0 ? "Start Product Tour" : "Restart"}
        </Button>
        <Admission reset />
      </div>
      {i >= 0 && (
        <div className="mt-3">
          <progress className="w-full" value={i + 1} max={11} />
          <p className="my-2">
            <b>Step {i + 1} of 11</b> · {steps[i]}
          </p>
          <div className="flex flex-wrap gap-3">
            <Button onClick={() => jump(i === 10 ? -1 : i + 1)}>
              {i === 10 ? "Finish" : "Next"}
            </Button>
            {i > 0 && <button onClick={() => jump(i - 1)}>Back</button>}
            {i < 10 && <button onClick={() => jump(i + 1)}>Skip step</button>}
            <button onClick={() => set(-1)}>Exit tour</button>
          </div>
        </div>
      )}
    </section>
  );
}
export function Snapshot() {
  const [scores, set] = useState<Record<string, [number, number]>>({});
  return (
    <section className="card box">
      <h2>Offline evaluation · Simulated AI</h2>
      <p>Saved synthetic regression results. Live evaluation is disabled.</p>
      <Summary load={set} />
      <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-4">
        {Object.entries(scores).map(([k, v]) => (
          <div
            className="rounded-lg bg-slate-50 p-3 text-sm break-words"
            key={k}
          >
            {k.replaceAll("_", " ")}
            <strong className="block text-lg">{v.join(" / ")}</strong>
          </div>
        ))}
      </div>
    </section>
  );
}
function Summary({
  load,
}: {
  load: (data: Record<string, [number, number]>) => void;
}) {
  const [failed, set] = useState(false);
  useEffect(() => {
    request("demo/results")
      .then((x) => load(x.metrics))
      .catch(() => set(true));
  }, [load]);
  return failed ? (
    <p>Results unavailable. Refresh to check your session.</p>
  ) : null;
}
