"use client";

import { ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { TitlesPanel } from "@/components/titles-panel";

export default function TitlesPage() {
  return <RequireAuth>
    <AppShell activePath="/titles">
      <TitlesPanel standalone />
      <footer className="page-footer"><ShieldCheck size={13} />Title access is resolved from the signed-in account.</footer>
    </AppShell>
  </RequireAuth>;
}
