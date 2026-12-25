export function authConfig() {
  const profile = process.env.APP_ENV || "local";
  if (
    (process.env.VERCEL ||
      ["demo", "staging", "production"].includes(profile)) &&
    (!["demo", "staging", "production"].includes(profile) ||
      process.env.REPLYFLOW_MODE !== (profile === "demo" ? "mock" : "supabase"))
  )
    throw new Error("Missing hosted profile");
  const mode = process.env.REPLYFLOW_MODE ?? "mock";
  if (mode === "mock") return null;
  const url = process.env.SUPABASE_URL ?? "",
    key = process.env.SUPABASE_PUBLISHABLE_KEY ?? "";
  if (
    mode !== "supabase" ||
    !/^sb_publishable_[\w-]+$/.test(key) ||
    !(
      /^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url) ||
      (!process.env.VERCEL &&
        ["local", "test"].includes(profile) &&
        /^http:\/\/127\.0\.0\.1:\d+$/.test(url))
    )
  )
    throw new Error("Invalid Supabase configuration. Mock fallback disabled.");
  return { url, key };
}
