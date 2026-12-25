import { NextResponse, type NextRequest } from "next/server";
import { createServerClient } from "@supabase/ssr";
import { authConfig } from "@/lib/config";
export async function GET(req: NextRequest) {
  const cfg = authConfig(),
    code = req.nextUrl.searchParams.get("code");
  const fail = () =>
    NextResponse.redirect(new URL("/auth/login?expired=1", req.url));
  if (!cfg || !code) return fail();
  const res = NextResponse.redirect(
    new URL(
      req.nextUrl.searchParams.get("flow") === "reset" ? "/auth/update" : "/",
      req.url,
    ),
  );
  const client = createServerClient(cfg.url, cfg.key, {
    cookies: {
      getAll: () => req.cookies.getAll(),
      setAll(items, extra) {
        items.forEach(({ name, value, options }) =>
          res.cookies.set(name, value, options),
        );
        Object.entries(extra).forEach(([k, v]) => res.headers.set(k, v));
      },
    },
  });
  const { error } = await client.auth.exchangeCodeForSession(code);
  res.headers.set("Cache-Control", "private,no-store");
  return error ? fail() : res;
}
