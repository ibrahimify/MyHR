"use client";

import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { ReportsPanel } from "@/components/reports-panel";

export default function ReportsPage() {
  return <RequireAuth>
    <AppShell activePath="/reports">
      <ReportsPanel standalone />
    </AppShell>
  </RequireAuth>;
}
