export type Role = "owner" | "agent" | "requester";
export type Priority = "low" | "normal" | "high" | "urgent";
export type TicketStatus = "new" | "triaged" | "in_progress" | "resolved" | "closed";

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  display_name: string;
}

export interface Organization {
  slug: string;
  name: string;
  role: Role;
  created_at: string;
}

export interface Me {
  user: User;
  organizations: Organization[];
}

export interface Ticket {
  id: number;
  organization: Pick<Organization, "slug" | "name">;
  requester: User;
  assignee: User | null;
  subject: string;
  description: string;
  priority: Priority;
  category: string;
  status: TicketStatus;
  first_response_due_at: string;
  first_responded_at: string | null;
  resolved_at: string | null;
  is_overdue: boolean;
  created_at: string;
  updated_at: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface ConversationEntry {
  id: number;
  author: User;
  kind: "reply" | "internal_note";
  body: string;
  created_at: string;
}

export interface AuditEvent {
  id: number;
  actor: User;
  action: "status" | "priority" | "assignment";
  from_value: string;
  to_value: string;
  created_at: string;
}

export interface Membership {
  user: User;
  role: Role;
  created_at: string;
}

export interface Metrics {
  total: number;
  open: number;
  resolved: number;
  overdue: number;
  average_first_response_seconds: number | null;
  average_resolution_seconds: number | null;
}

