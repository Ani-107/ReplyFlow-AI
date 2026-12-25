"use client";
import Link from "next/link";
import { useState } from "react";
import { createBrowserClient } from "@supabase/ssr";
import { Send } from "lucide-react";
import { Button } from "@/components/ui/button";
const labels: Record<string, string> = {
  login: "Sign in",
  register: "Create account",
  reset: "Reset password",
  update: "Choose a new password",
  logout: "Sign out",
};
export default function AuthForm({
  screen,
  expired,
  config,
}: {
  screen: string;
  expired: boolean;
  config: { url: string; key: string } | null;
}) {
  const [message, show] = useState(
      expired ? "This link is invalid or expired. Request a fresh link." : "",
    ),
    [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!config) return;
    const form = new FormData(e.currentTarget);
    const email = String(form.get("email") ?? "").trim(),
      password = String(form.get("password") ?? "");
    const callback = location.origin + "/auth/callback";
    setBusy(true);
    show("");
    try {
      const { auth } = createBrowserClient(config.url, config.key);
      if (screen === "logout") {
        const { error } = await auth.signOut({ scope: "local" });
        if (error) throw error;
        location.replace("/auth/login");
        return;
      }
      if (screen === "reset") {
        const { error } = await auth.resetPasswordForEmail(email, {
          redirectTo: callback + "?flow=reset",
        });
        if (error) throw error;
        show(
          "If the address is registered, check your inbox for the reset link.",
        );
        return;
      }
      if (screen === "update") {
        const { error } = await auth.updateUser({ password });
        if (error) throw error;
        location.replace("/");
        return;
      }
      const result =
        screen === "register"
          ? await auth.signUp({
              email,
              password,
              options: { emailRedirectTo: callback },
            })
          : await auth.signInWithPassword({ email, password });
      if (result.error) throw result.error;
      if (result.data.session) {
        location.replace("/");
        return;
      }
      show(
        "Check your inbox to confirm registration. Membership is granted separately.",
      );
    } catch {
      show(
        screen === "login"
          ? "Unable to sign in. Check your credentials and connection."
          : "Request failed. Check your connection or request a fresh link.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="min-h-screen grid place-items-center p-5 bg-slate-100">
      <section className="card p-8 w-full max-w-md">
        <div className="flex items-center gap-2 font-bold text-xl mb-8">
          <span className="p-2 rounded-lg bg-blue-600 text-white">
            <Send />
          </span>
          ReplyFlow AI
        </div>
        <h1>{labels[screen]}</h1>
        {config ? (
          <form onSubmit={submit} className="grid gap-5 mt-6">
            {screen !== "logout" && screen !== "update" && (
              <label>
                Work email
                <input
                  required
                  name="email"
                  type="email"
                  autoComplete="email"
                  className="block w-full border border-slate-300 rounded-lg p-3 mt-2"
                />
              </label>
            )}
            {screen !== "logout" && screen !== "reset" && (
              <label>
                Password
                <input
                  required
                  name="password"
                  type="password"
                  minLength={screen === "login" ? 1 : 10}
                  autoComplete={
                    screen === "login" ? "current-password" : "new-password"
                  }
                  className="block w-full border border-slate-300 rounded-lg p-3 mt-2"
                />
              </label>
            )}
            <Button disabled={busy}>
              {busy ? "Working…" : labels[screen]}
            </Button>
            {message && <p role="status">{message}</p>}
          </form>
        ) : (
          <p className="my-5">
            Local mock mode · Supabase authentication is disabled.
          </p>
        )}
        <div className="flex justify-between gap-3 mt-6">
          {config && screen === "login" ? (
            <>
              <Link className="link" href="/auth/register">
                Create account
              </Link>
              <Link className="link" href="/auth/reset">
                Forgot password?
              </Link>
            </>
          ) : (
            <Link
              className="link"
              href={config && screen !== "logout" ? "/auth/login" : "/"}
            >
              Back
            </Link>
          )}
        </div>
      </section>
    </div>
  );
}
