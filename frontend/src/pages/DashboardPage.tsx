import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../api";
import { Card, Alert, Spinner } from "../components/ui";
import { duration } from "../format";
import type { Metrics, Organization } from "../types";

export function DashboardPage({ organization }: { organization: Organization }) {
  const query = useQuery({
    queryKey: ["metrics", organization.slug],
    queryFn: () => api<Metrics>(`/api/metrics/?organization=${organization.slug}`),
  });
  if (query.isLoading) return <Spinner label="Calculating support metrics" />;
  if (query.isError || !query.data) return <Alert>{query.error?.message ?? "Metrics are unavailable."}</Alert>;
  const metrics = query.data;
  const cards = [
    ["Open tickets", metrics.open, "Active workload"],
    ["Overdue", metrics.overdue, "Awaiting first response"],
    ["Resolved", metrics.resolved, "Resolved or closed"],
    ["First response", duration(metrics.average_first_response_seconds), "Average across answered tickets"],
  ];
  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-sm font-semibold text-cyan-300">{organization.name}</p><h1 className="mt-1 text-3xl font-bold tracking-tight">Support overview</h1><p className="mt-2 text-slate-400">Live metrics from the organization’s ticket database.</p></div><Link to="/tickets" className="text-sm font-semibold text-cyan-300 hover:text-cyan-200">Open ticket inbox →</Link></div>
      <div className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(([label, value, caption]) => <Card key={label as string}><p className="text-sm text-slate-400">{label}</p><p className={`mt-3 text-3xl font-bold ${label === "Overdue" && Number(value) > 0 ? "text-rose-300" : "text-slate-50"}`}>{value}</p><p className="mt-2 text-xs text-slate-500">{caption}</p></Card>)}
      </div>
      <Card className="mt-6"><div className="flex flex-wrap items-center justify-between gap-4"><div><h2 className="font-semibold">24/7 response policy</h2><p className="mt-1 text-sm text-slate-400">Urgent 1h · High 4h · Normal 12h · Low 24h. Calendar time includes nights, weekends, and holidays.</p></div><p className="text-sm text-slate-400">{metrics.total} total tickets</p></div></Card>
    </div>
  );
}

