import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";

import { api } from "../api";
import { Alert, Badge, Button, Card, Field, Select, Spinner, Textarea } from "../components/ui";
import { dateTime, humanize } from "../format";
import type { AuditEvent, ConversationEntry, Organization, Priority, Ticket, TicketStatus, User } from "../types";

const transitions: Record<TicketStatus, TicketStatus[]> = {
  new: ["triaged"],
  triaged: ["in_progress"],
  in_progress: ["resolved"],
  resolved: ["in_progress", "closed"],
  closed: [],
};

export function TicketDetailPage({ organization }: { organization: Organization }) {
  const { ticketId } = useParams();
  const id = Number(ticketId);
  const staff = organization.role === "owner" || organization.role === "agent";
  const client = useQueryClient();
  const ticketQuery = useQuery({ queryKey: ["ticket", id], queryFn: () => api<Ticket>(`/api/tickets/${id}/`) });
  const entriesQuery = useQuery({ queryKey: ["entries", id], queryFn: () => api<ConversationEntry[]>(`/api/tickets/${id}/entries/`), enabled: Number.isFinite(id) });
  const auditQuery = useQuery({ queryKey: ["audit", id], queryFn: () => api<AuditEvent[]>(`/api/tickets/${id}/audit/`), enabled: staff && Number.isFinite(id) });
  const assigneesQuery = useQuery({ queryKey: ["assignees", organization.slug], queryFn: () => api<User[]>(`/api/organizations/${organization.slug}/assignees/`), enabled: staff });
  const update = useMutation({
    mutationFn: (body: Record<string, unknown>) => api<Ticket>(`/api/tickets/${id}/`, { method: "PATCH", body: JSON.stringify(body) }),
    onSuccess: () => { void client.invalidateQueries({ queryKey: ["ticket", id] }); void client.invalidateQueries({ queryKey: ["audit", id] }); void client.invalidateQueries({ queryKey: ["tickets"] }); void client.invalidateQueries({ queryKey: ["metrics"] }); },
  });

  if (ticketQuery.isLoading) return <Spinner label="Opening ticket" />;
  if (ticketQuery.isError || !ticketQuery.data) return <Alert>{ticketQuery.error?.message ?? "Ticket not found."}</Alert>;
  const ticket = ticketQuery.data;
  if (ticket.organization.slug !== organization.slug) return <Alert>This ticket belongs to another workspace. Switch organizations to view it.</Alert>;

  return (
    <div>
      <Link to="/tickets" className="text-sm font-semibold text-cyan-300">← Back to inbox</Link>
      <div className="mt-5 flex flex-wrap items-start justify-between gap-4"><div className="min-w-0"><div className="flex flex-wrap items-center gap-2 text-sm text-slate-400"><span>Ticket #{ticket.id}</span><Badge value={humanize(ticket.status)} tone={ticket.status === "resolved" || ticket.status === "closed" ? "good" : "neutral"} />{ticket.is_overdue && <Badge value="Response overdue" tone="danger" />}</div><h1 className="mt-3 text-3xl font-bold tracking-tight">{ticket.subject}</h1><p className="mt-2 text-sm text-slate-400">Opened by {ticket.requester.display_name} on {dateTime(ticket.created_at)}</p></div>{staff && transitions[ticket.status].length > 0 && <div className="flex flex-wrap gap-2">{transitions[ticket.status].map((next) => <Button key={next} onClick={() => update.mutate({ status: next })} disabled={update.isPending}>{next === "in_progress" && ticket.status === "resolved" ? "Reopen" : humanize(next)}</Button>)}</div>}</div>
      {update.isError && <div className="mt-4"><Alert>{update.error.message}</Alert></div>}
      <div className="mt-7 grid gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div className="grid gap-6">
          <Card><h2 className="text-lg font-semibold">Conversation</h2><div className="mt-5 grid gap-4"><ConversationBubble label={`${ticket.requester.display_name} · original request`} body={ticket.description} time={ticket.created_at} />{entriesQuery.isLoading && <Spinner label="Loading conversation" />}{entriesQuery.isError && <Alert>{entriesQuery.error.message}</Alert>}{entriesQuery.data?.map((entry) => <ConversationBubble key={entry.id} label={`${entry.author.display_name} · ${entry.kind === "internal_note" ? "internal note" : "reply"}`} body={entry.body} time={entry.created_at} internal={entry.kind === "internal_note"} />)}</div></Card>
          <ReplyComposer ticketId={id} canNote={staff} />
          {staff && <Card><h2 className="text-lg font-semibold">Audit timeline</h2><p className="mt-1 text-sm text-slate-400">Assignment, priority, and status changes.</p>{auditQuery.isLoading && <Spinner label="Loading audit history" />}{auditQuery.isError && <div className="mt-4"><Alert>{auditQuery.error.message}</Alert></div>}{auditQuery.data?.length === 0 && <p className="mt-5 text-sm text-slate-500">No tracked changes yet.</p>}<ol className="mt-5 grid gap-4">{auditQuery.data?.map((event) => <li key={event.id} className="border-l-2 border-slate-700 pl-4"><p className="text-sm"><span className="font-semibold">{event.actor.display_name}</span> changed {event.action} from <span className="text-slate-400">{event.from_value || "none"}</span> to <span className="text-slate-200">{event.to_value || "none"}</span></p><p className="mt-1 text-xs text-slate-500">{dateTime(event.created_at)}</p></li>)}</ol></Card>}
        </div>
        <aside><Card className="xl:sticky xl:top-6"><h2 className="font-semibold">Ticket details</h2><dl className="mt-5 grid gap-5 text-sm"><Detail label="Priority">{staff ? <Select aria-label="Priority" value={ticket.priority} disabled={update.isPending} onChange={(event) => update.mutate({ priority: event.target.value as Priority })}>{["urgent", "high", "normal", "low"].map((item) => <option key={item} value={item}>{humanize(item)}</option>)}</Select> : <Badge value={humanize(ticket.priority)} tone={ticket.priority === "urgent" ? "danger" : ticket.priority === "high" ? "warn" : "neutral"} />}</Detail><Detail label="Category"><span>{ticket.category}</span></Detail><Detail label="Assignee">{staff ? <Select aria-label="Assignee" value={ticket.assignee?.id ?? ""} disabled={update.isPending || assigneesQuery.isLoading} onChange={(event) => update.mutate({ assignee_id: event.target.value ? Number(event.target.value) : null })}><option value="">Unassigned</option>{assigneesQuery.data?.map((user) => <option key={user.id} value={user.id}>{user.display_name}</option>)}</Select> : <span>{ticket.assignee?.display_name ?? "Unassigned"}</span>}</Detail><Detail label="First response due"><span className={ticket.is_overdue ? "text-rose-300" : ""}>{dateTime(ticket.first_response_due_at)}</span></Detail><Detail label="First responded"><span>{ticket.first_responded_at ? dateTime(ticket.first_responded_at) : "Awaiting response"}</span></Detail><Detail label="Last updated"><span>{dateTime(ticket.updated_at)}</span></Detail></dl></Card></aside>
      </div>
    </div>
  );
}

function ConversationBubble({ label, body, time, internal = false }: { label: string; body: string; time: string; internal?: boolean }) {
  return <article className={`rounded-xl border p-4 ${internal ? "border-amber-500/30 bg-amber-500/10" : "border-slate-800 bg-slate-950/60"}`}><div className="flex flex-wrap justify-between gap-2"><p className={`text-sm font-semibold ${internal ? "text-amber-200" : "text-slate-200"}`}>{label}</p><time className="text-xs text-slate-500">{dateTime(time)}</time></div><p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-300">{body}</p></article>;
}

function ReplyComposer({ ticketId, canNote }: { ticketId: number; canNote: boolean }) {
  const [reply, setReply] = useState("");
  const [note, setNote] = useState("");
  const client = useQueryClient();
  const add = useMutation({
    mutationFn: ({ kind, body }: { kind: "reply" | "internal_note"; body: string }) => api(`/api/tickets/${ticketId}/entries/`, { method: "POST", body: JSON.stringify({ kind, body }) }),
    onSuccess: (_, variables) => { if (variables.kind === "reply") setReply(""); else setNote(""); void client.invalidateQueries({ queryKey: ["entries", ticketId] }); void client.invalidateQueries({ queryKey: ["ticket", ticketId] }); void client.invalidateQueries({ queryKey: ["metrics"] }); },
  });
  const submit = (event: FormEvent, kind: "reply" | "internal_note", body: string) => { event.preventDefault(); add.mutate({ kind, body }); };
  return <div className={`grid gap-6 ${canNote ? "lg:grid-cols-2" : ""}`}><Card><h2 className="font-semibold">Reply to conversation</h2><p className="mt-1 text-sm text-slate-400">Visible to the requester and support team.</p><form className="mt-4 grid gap-3" onSubmit={(event) => submit(event, "reply", reply)}>{add.isError && <Alert>{add.error.message}</Alert>}<Field label="Customer-visible reply"><Textarea required value={reply} onChange={(event) => setReply(event.target.value)} /></Field><Button className="justify-self-end" disabled={add.isPending || !reply.trim()} type="submit">Send reply</Button></form></Card>{canNote && <Card className="border-amber-500/20"><h2 className="font-semibold text-amber-200">Internal note</h2><p className="mt-1 text-sm text-slate-400">Agent-only. Requesters never receive this content.</p><form className="mt-4 grid gap-3" onSubmit={(event) => submit(event, "internal_note", note)}><Field label="Private note"><Textarea required value={note} onChange={(event) => setNote(event.target.value)} /></Field><Button className="justify-self-end" variant="secondary" disabled={add.isPending || !note.trim()} type="submit">Add internal note</Button></form></Card>}</div>;
}

function Detail({ label, children }: { label: string; children: ReactNode }) {
  return <div><dt className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">{label}</dt><dd>{children}</dd></div>;
}

