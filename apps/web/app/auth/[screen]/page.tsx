import { authConfig } from "@/lib/config";
import { notFound } from "next/navigation";
import AuthForm from "./form";
export const dynamic = "force-dynamic";
export default async function Screen({
  params,
  searchParams,
}: {
  searchParams: Promise<{ expired?: string }>;
  params: Promise<{ screen: string }>;
}) {
  const { screen } = await params;
  if (!["login", "register", "reset", "update", "logout"].includes(screen))
    notFound();
  return (
    <AuthForm
      expired={(await searchParams).expired === "1"}
      screen={screen}
      config={authConfig()}
    />
  );
}
