import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api } from "../api";
import { Alert, Button, Card, Field, Input, Select, Textarea } from "../components/ui";
import type { Organization, Priority, Ticket } from "../types";

export function CreateTicketPage({ organization }: { organization: Organization }) {
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<Priority>("normal");
  const [category, setCategory] = useState("General");
  const navigate = useNavigate();
  const client = useQueryClient();
  const create = useMutation({
    mutationFn: () => api<Ticket>("/api/tickets/", { method: "POST", body: JSON.stringify({ organization_slug: organization.slug, subject, description, priority, category }) }),
    onSuccess: (ticket) => { void client.invalidateQueries({ queryKey: ["tickets"] }); navigate(`/tickets/${ticket.id}`); },
  });
  const submit = (event: FormEvent) => { event.preventDefault(); create.mutate(); };
  return (
    <div className="mx-auto max-w-3xl"><Link to="/tickets" className="text-sm font-semibold text-cyan-300">← Back to inbox</Link><h1 className="mt-5 text-3xl font-bold">Open a support ticket</h1><p className="mt-2 text-slate-400">Tell the {organization.name} support team what happened and what you expected.</p><Card className="mt-7"><form className="grid gap-5" onSubmit={submit}>{create.isError && <Alert>{create.error.message}</Alert>}<Field label="Subject"><Input required maxLength={200} value={subject} onChange={(event) => setSubject(event.target.value)} placeholder="A short summary of the problem" /></Field><Field label="Description" hint="Include steps, timestamps, and impact. Do not include secrets."><Textarea required value={description} onChange={(event) => setDescription(event.target.value)} placeholder="What is happening?" /></Field><div className="grid gap-5 sm:grid-cols-2"><Field label="Priority"><Select value={priority} onChange={(event) => setPriority(event.target.value as Priority)}><option value="low">Low · 24h</option><option value="normal">Normal · 12h</option><option value="high">High · 4h</option><option value="urgent">Urgent · 1h</option></Select></Field><Field label="Category"><Input required maxLength={80} value={category} onChange={(event) => setCategory(event.target.value)} /></Field></div><div className="flex justify-end gap-3"><Button type="button" variant="secondary" onClick={() => navigate("/tickets")}>Cancel</Button><Button disabled={create.isPending} type="submit">{create.isPending ? "Opening…" : "Open ticket"}</Button></div></form></Card></div>
  );
}
