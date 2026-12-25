import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { type Account } from "./shared";
export async function manage(action: string, value = "", target?: string) {
  const res = await fetch("/api/manage", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action, value, target }),
  });
  if (!res.ok) throw new Error("Unable to save. Check access and the user ID.");
}
export default function Settings({ account: a }: { account: Account }) {
  const [error, show] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    try {
      await manage(
        String(form.get("action")),
        String(form.get("value")),
        form.get("target")?.toString(),
      );
      location.reload();
    } catch {
      show("Could not save. Verify membership, role and connection.");
    }
  }
  return (
    <div className="space-y-5">
      <section className="card box">
        <div className="flex justify-between">
          <h2>{a.role} · Profile</h2>
          <Link className="link" href="/auth/logout">
            Sign out
          </Link>
        </div>
        <p className="my-3 break-all">User ID {a.user}</p>
        {error && <p role="alert">{error}</p>}
        {["profile", ...(a.role === "ADMIN" ? ["organization"] : [])].map(
          (x) => (
            <form
              key={x}
              onSubmit={submit}
              className="flex flex-wrap gap-3 items-end mt-3"
            >
              <input type="hidden" name="action" value={x} />
              <label className="capitalize">
                {x} name
                <input
                  required
                  maxLength={80}
                  className="block rounded border border-slate-300 p-2 mt-1"
                  name="value"
                  defaultValue={x === "profile" ? a.name : a.organization}
                />
              </label>
              <Button>Save {x}</Button>
            </form>
          ),
        )}
      </section>
      {a.role === "ADMIN" && (
        <section className="card box">
          <h2>Employee access</h2>
          {a.members.map((m) => (
            <p key={m.user_id} className="my-3 break-all">
              {m.name} · {m.active ? m.role : "Disabled"} · {m.user_id}
            </p>
          ))}
          <form className="flex flex-wrap gap-2" onSubmit={submit}>
            <input name="action" type="hidden" value="member" />
            <input
              className="border rounded p-2"
              required
              name="target"
              aria-label="Member UUID"
              placeholder="Registered user UUID"
            />
            <select aria-label="Role" name="value">
              {["EMPLOYEE", "MANAGER", "ADMIN", "DISABLED"].map((r) => (
                <option key={r}>{r}</option>
              ))}
            </select>
            <Button>Update access</Button>
          </form>
        </section>
      )}
      <section className="card box">
        <h2>Integrations</h2>
        {a.providers.map((x) => (
          <div key={x.provider} className="task">
            {x.provider}
            <strong>
              {x.provider === "OpenAI" && a.ai_config?.mode === "live"
                ? a.ai_config.ready
                  ? "Configured · opt-in"
                  : "Missing configuration"
                : x.enabled
                  ? "Connected"
                  : "Disconnected"}
            </strong>
          </div>
        ))}
      </section>
      {a.role !== "EMPLOYEE" && (
        <section className="card box">
          <h2>Recent activity</h2>
          {a.events.map((x, i) => (
            <p className="mt-3 break-all" key={i}>
              {new Date(x.created_at).toLocaleString()} · {x.action} ·{" "}
              {a.members.find((m) => m.user_id === x.actor)?.name ?? x.actor} ·{" "}
              {x.target}
            </p>
          ))}
        </section>
      )}
    </div>
  );
}
