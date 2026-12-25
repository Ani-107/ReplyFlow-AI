import { NextResponse, type NextRequest } from "next/server";
import { createServerClient } from "@supabase/ssr";
import { authConfig } from "./lib/config";
export async function proxy(request: NextRequest) {
  if (process.env.MAINTENANCE === "true")
    return request.nextUrl.pathname.startsWith("/api/")
      ? NextResponse.json({ detail: "Maintenance" }, { status: 503 })
      : NextResponse.rewrite(new URL("/maintenance", request.url));
  const cfg = authConfig();
  const api = request.nextUrl.pathname.startsWith("/api/");
  const headers = new Headers(request.headers);
  headers.delete("authorization");
  headers.set("x-replyflow-mode", cfg ? "supabase" : "mock");
  if (
    api &&
    request.method !== "GET" &&
    (request.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !==
      "application/json" ||
      request.headers.get("sec-fetch-site") === "cross-site")
  )
    return NextResponse.json(
      { detail: "Invalid origin or content type" },
      { status: 403 },
    );
  const pass = () => NextResponse.next({ request: { headers } });
  if (!cfg) return pass();
  const cookies: ((response: NextResponse) => void)[] = [];
  const client = createServerClient(cfg.url, cfg.key, {
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll(items, extra) {
        items.forEach(({ name, value }) => request.cookies.set(name, value));
        headers.set("cookie", request.cookies.toString());
        cookies.push((r) => {
          items.forEach(({ name, value, options }) =>
            r.cookies.set(name, value, options),
          );
          Object.entries(extra).forEach(([k, v]) => r.headers.set(k, v));
        });
      },
    },
  });
  const {
    data: { user },
  } = await client.auth.getUser();
  let result: NextResponse;
  if (!user || user.is_anonymous) {
    result = api
      ? NextResponse.json({ detail: "Sign in to continue." }, { status: 401 })
      : NextResponse.redirect(new URL("/auth/login", request.url));
  } else {
    if (api) {
      // Only transport a token. FastAPI independently confirms its subject with Auth.
      const {
        data: { session },
      } = await client.auth.getSession();
      if (!session)
        return NextResponse.json(
          { detail: "Session expired" },
          { status: 401 },
        );
      headers.set("authorization", "Bearer " + session.access_token);
      headers.delete("cookie");
    }
    result = pass();
  }
  cookies.forEach((fn) => fn(result));
  result.headers.set("Cache-Control", "private,no-store");
  return result;
}
export const config = { matcher: ["/", "/api/:path*"] };
