import { NextRequest, NextResponse } from "next/server";
import { authConfig } from "@/lib/config";
async function forward(req: NextRequest) {
  const path = req.nextUrl.pathname;
  if (
    !/^\/api\/(state|demo\/(?:enter|reset|results)|manage|reviews(?:\/(?:settings|M\d{4}))?|(?:simulation|follow-ups|evaluations)(?:\/[a-zA-Z0-9-]+){0,2}|ai\/(?:analyze|generate-draft|regenerate|validate|status|usage|history\/M\d{4})|threads\/\d+|knowledge\/(?:BN-\d+|upload|ingest|search|reindex|indexing-status|documents(?:\/BN-\d+(?:\/chunks)?)?)|rag\/(?:generate|retrieve|validate|metrics|citations\/M\d{4}))$/.test(
      path,
    )
  )
    return NextResponse.json({ detail: "Unknown endpoint" }, { status: 404 });
  if (
    process.env.APP_ENV === "demo" &&
    (path.startsWith("/api/evaluations") || path === "/api/manage")
  )
    return NextResponse.json(
      { detail: "Unavailable in demo" },
      { status: 403 },
    );
  const profile = process.env.APP_ENV || "local";
  const hosted = ["demo", "staging", "production"].includes(profile);
  const base = hosted
    ? process.env.BACKEND_URL
    : process.env.INTERNAL_API_URL ||
      process.env.BACKEND_URL ||
      "http://127.0.0.1:8000";
  const origin = process.env.FRONTEND_URL;
  const valid = (s?: string) => !!s && /^https:\/\/[a-z0-9.-]+$/.test(s);
  if (
    !base ||
    (!hosted && (process.env.VERCEL || !["local", "test"].includes(profile))) ||
    (hosted &&
      (!valid(base) ||
        !valid(origin) ||
        base === origin ||
        process.env.INTERNAL_API_URL ||
        !/^[A-Za-z0-9_-]{32,128}$/.test(process.env.PROXY_SECRET || "") ||
        process.env.REPLYFLOW_MODE !==
          (profile === "demo" ? "mock" : "supabase")))
  )
    return NextResponse.json(
      { detail: "Deployment configuration unavailable" },
      { status: 503 },
    );
  let payload: string | undefined;
  if (req.method === "POST") {
    if (origin && req.headers.get("origin") !== origin)
      return NextResponse.json({ detail: "Origin denied" }, { status: 403 });
    const limit = profile === "demo" ? 65536 : 1500000;
    const reader = req.body?.getReader();
    if (!reader)
      return NextResponse.json({ detail: "JSON required" }, { status: 400 });
    const decoder = new TextDecoder();
    let size = 0;
    payload = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) {
        await reader.cancel();
        return NextResponse.json(
          { detail: "Request too large" },
          { status: 413 },
        );
      }
      payload += decoder.decode(value, { stream: true });
    }
    payload += decoder.decode();
  }
  const mode = authConfig() ? "supabase" : "mock";
  const headers = new Headers({
    "x-replyflow-mode": mode,
    "content-type": "application/json",
  });
  if (hosted && process.env.PROXY_SECRET)
    headers.set("x-rf-proxy", process.env.PROXY_SECRET);
  if (process.env.FRONTEND_URL) headers.set("origin", process.env.FRONTEND_URL);
  const visit = req.cookies.get("rf_visit")?.value;
  if (visit && /^[a-zA-Z0-9_-]+$/.test(visit))
    headers.set("cookie", "rf_visit=" + visit);
  else if (!hosted && mode === "mock" && req.cookies.has("rf_demo"))
    headers.set("cookie", "rf_demo=" + req.cookies.get("rf_demo")!.value);
  if (mode === "supabase") {
    const token = req.headers.get("authorization");
    if (!token)
      return NextResponse.json({ detail: "Sign in required" }, { status: 401 });
    headers.set("authorization", token);
  }
  try {
    const upstream = await fetch(base + path, {
      method: req.method,
      headers,
      body: payload,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(65000),
    });
    const result = NextResponse.json(await upstream.json(), {
      status: upstream.status,
      headers: { "Cache-Control": "private, no-store" },
    });
    const requestId = upstream.headers.get("x-request-id");
    if (requestId) result.headers.set("x-request-id", requestId);
    const cookie = upstream.headers.get("set-cookie");
    if (
      mode === "mock" &&
      (cookie?.startsWith("rf_demo=") || cookie?.startsWith("rf_visit="))
    )
      result.headers.set("set-cookie", cookie);
    return result;
  } catch {
    return NextResponse.json(
      { detail: "Backend unavailable. No fallback enabled." },
      { status: 503 },
    );
  }
}
export { forward as GET, forward as POST };
