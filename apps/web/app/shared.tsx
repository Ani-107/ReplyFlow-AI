export type AiRun = {
  id: string;
  model: string;
  mode: string;
  operation: string;
  latency_ms: number;
  input_tokens: number;
  output_tokens: number;
  finished: string;
  validation_status: string;
};
export type Intelligence = {
  classification: string;
  primary_intent: string;
  secondary_intents: string[];
  priority: string;
  sentiment: string;
  explanation: string;
  extracted_fields: Record<string, string | number | null>;
  missing_fields: string[];
  uncertainty_reasons: string[];
  escalation_reason: string | null;
  recommended_action: string;
  resolved_date: string | null;
};
export type Row = {
  ai?: Intelligence;
  ai_meta?: AiRun;
  draft_meta?: AiRun;
  human_edit?: boolean;
  subject_draft?: string;
  id: number;
  assigned?: string;
  email_id: string;
  customer_id: string;
  thread_id: string;
  conversation_history: {
    sender: string;
    body: string;
    at: string;
    message_id: string;
  }[];
  name: string;
  email: string;
  kind: string;
  subject: string;
  body: string;
  area: string;
  service: string;
  rooms: string;
  received: string;
  status: string;
  draft: string;
  due: string;
  version: number;
  hold: boolean;
  approved: boolean;
  history: { actor: string; at: string; action: string; revision?: number }[];
};
export type Doc = {
  id: string;
  section: string;
  title: string;
  text: string;
  state: string;
  effective: string | null;
  author: string;
  created?: string;
  version: number;
};
export type Account = {
  ai_config?: { mode: string; ready: boolean; model: string };
  user: string;
  name: string;
  role: string;
  organization: string;
  members: { name: string; user_id: string; role: string; active: boolean }[];
  providers: { provider: string; enabled: boolean }[];
  events: {
    actor: string;
    target: string;
    action: string;
    created_at: string;
  }[];
  runs: { created_at: string; metric: string; passed: number; total: number }[];
};
export type Data = {
  demo?: boolean;
  account?: Account;
  documents: Doc[];
  summary: {
    primary: number;
    splits: Record<string, number>;
    categories: Record<string, number>;
  };
  rows: Row[];
  guide: Record<string, string>;
  now: string;
};
export type Update = (
  action: string,
  value?: string,
  review?: { checks: string[]; note: string; category: string },
) => Promise<void>;
export const initials = (s: string) =>
  s
    .split(" ")
    .map((x) => x[0])
    .join("");
export function Avatar({ r }: { r: Row }) {
  return <span className={"avatar av" + (r.id % 5)}>{initials(r.name)}</span>;
}
export const when = (s: string) =>
  new Date(s).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
export function Badge({ s }: { s: string }) {
  return <span className={"badge " + s.split(" ")[0]}>{s}</span>;
}
export function Table({
  rows,
  open,
  now,
}: {
  rows: Row[];
  open: (r: Row) => void;
  now: string;
}) {
  return (
    <div>
      {rows.length === 0 && <p className="p-6">No matching inquiries.</p>}
      {rows.length > 0 && (
        <div className="tablerow labels">
          <span>Customer</span>
          <span>Subject</span>
          <span>Category</span>
          <span>Status</span>
          <span>Received</span>
        </div>
      )}
      {rows.map((r) => {
        const m = Math.floor(
          (Date.parse(now) - Date.parse(r.received)) / 60000,
        );
        return (
          <button key={r.id} className="tablerow" onClick={() => open(r)}>
            <strong className="flex items-center gap-3">
              <Avatar r={r} />
              {r.name}
            </strong>
            <span className="truncate">{r.subject}</span>
            <span>{r.kind}</span>
            <div>
              <Badge s={r.status} />
            </div>
            <span>
              {m < 60
                ? m + "m ago"
                : m < 1440
                  ? Math.floor(m / 60) + "h ago"
                  : Math.floor(m / 1440) + "d ago"}
            </span>
          </button>
        );
      })}
    </div>
  );
}
