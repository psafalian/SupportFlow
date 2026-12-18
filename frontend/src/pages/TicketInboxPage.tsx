import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { api, exportUrl } from "../api";
import { Badge, Button, Card, EmptyState, Input, Select, Spinner, Alert } from "../components/ui";
import { dateTime, humanize } from "../format";
import type { Organization, Paginated, Ticket } from "../types";

export function TicketInboxPage({ organization }: { organization: Organization }) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [overdue, setOverdue] = useState(false);
  const [ordering, setOrdering] = useState("-updated_at");
  const [page, setPage] = useState(1);
  const params = new URLSearchParams({ organization: organization.slug, page: String(page), ordering });
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  if (priority) params.set("priority", priority);
  if (overdue) params.set("overdue", "true");
  const query = useQuery({
    queryKey: ["tickets", organization.slug, search, status, priority, overdue, ordering, page],
    queryFn: () => api<Paginated<Ticket>>(`/api/tickets/?${params.toString()}`),
  });

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-sm font-semibold text-cyan-300">{organization.name}</p><h1 className="mt-1 text-3xl font-bold tracking-tight">Ticket inbox</h1><p className="mt-2 text-slate-400">Search, prioritize, and keep every response on time.</p></div><div className="flex gap-2">{organization.role === "requester" && <Link to="/tickets/new" className="inline-flex min-h-10 items-center rounded-lg bg-cyan-400 px-4 text-sm font-semibold text-slate-950 hover:bg-cyan-300">Open a ticket</Link>}<a href={exportUrl(params)} className="inline-flex min-h-10 items-center rounded-lg border border-slate-600 bg-slate-800 px-4 text-sm font-semibold hover:bg-slate-700">Export CSV</a></div></div>
      <Card className="mt-7">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-[2fr_1fr_1fr_1fr_auto]">
          <Input aria-label="Search tickets" placeholder="Search subject, description, category…" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} />
          <Select aria-label="Filter by status" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }}><option value="">All statuses</option>{["new", "triaged", "in_progress", "resolved", "closed"].map((value) => <option key={value} value={value}>{humanize(value)}</option>)}</Select>
          <Select aria-label="Filter by priority" value={priority} onChange={(event) => { setPriority(event.target.value); setPage(1); }}><option value="">All priorities</option>{["urgent", "high", "normal", "low"].map((value) => <option key={value} value={value}>{humanize(value)}</option>)}</Select>
          <Select aria-label="Sort tickets" value={ordering} onChange={(event) => setOrdering(event.target.value)}><option value="-updated_at">Recently updated</option><option value="first_response_due_at">Response deadline</option><option value="-created_at">Newest first</option><option value="priority">Priority</option></Select>
          <label className="flex min-h-11 items-center gap-2 rounded-lg border border-slate-700 px-3 text-sm text-slate-300"><input type="checkbox" checked={overdue} onChange={(event) => { setOverdue(event.target.checked); setPage(1); }} className="size-4 accent-cyan-400" />Overdue</label>
        </div>
      </Card>
      <div className="mt-5">
        {query.isLoading && <Spinner label="Loading tickets" />}
        {query.isError && <Alert>{query.error.message}</Alert>}
        {query.data?.results.length === 0 && <EmptyState title="No tickets match"><p>Try clearing a filter, or open a new request.</p></EmptyState>}
        {query.data && query.data.results.length > 0 && <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/60"><div className="hidden grid-cols-[minmax(260px,2fr)_120px_120px_180px] gap-4 border-b border-slate-800 px-5 py-3 text-xs font-semibold uppercase tracking-wider text-slate-500 md:grid"><span>Ticket</span><span>Status</span><span>Priority</span><span>Response due</span></div>{query.data.results.map((ticket) => <Link key={ticket.id} to={`/tickets/${ticket.id}`} className="grid gap-3 border-b border-slate-800/80 px-5 py-4 transition last:border-0 hover:bg-slate-800/50 md:grid-cols-[minmax(260px,2fr)_120px_120px_180px] md:items-center"><div className="min-w-0"><div className="flex items-center gap-2"><span className="text-xs text-slate-500">#{ticket.id}</span>{ticket.is_overdue && <Badge value="Overdue" tone="danger" />}</div><p className="mt-1 truncate font-semibold">{ticket.subject}</p><p className="mt-1 truncate text-sm text-slate-400">{ticket.requester.display_name} · {ticket.category}</p></div><div><Badge value={humanize(ticket.status)} tone={ticket.status === "resolved" || ticket.status === "closed" ? "good" : "neutral"} /></div><div><Badge value={humanize(ticket.priority)} tone={ticket.priority === "urgent" ? "danger" : ticket.priority === "high" ? "warn" : "neutral"} /></div><div className={`text-sm ${ticket.is_overdue ? "text-rose-300" : "text-slate-400"}`}>{dateTime(ticket.first_response_due_at)}</div></Link>)}</div>}
        {query.data && query.data.count > 0 && <div className="mt-4 flex items-center justify-between text-sm text-slate-400"><span>{query.data.count} ticket{query.data.count === 1 ? "" : "s"}</span><div className="flex gap-2"><Button variant="secondary" disabled={!query.data.previous} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</Button><Button variant="secondary" disabled={!query.data.next} onClick={() => setPage((value) => value + 1)}>Next</Button></div></div>}
      </div>
    </div>
  );
}

