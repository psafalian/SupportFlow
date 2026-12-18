# Architecture

SupportFlow is a modular monolith: one Django process owns authentication, tenancy, tickets, conversations, audit, metrics, and exports; one React client consumes its REST API; PostgreSQL is the only stateful service.

```mermaid
flowchart LR
    Browser[React + TanStack Query] -->|Session cookie + CSRF token| API[Django REST Framework]
    API --> Auth[Organizations and membership]
    API --> Tickets[Tickets service]
    Tickets --> Conversations[Replies and internal notes]
    Tickets --> Audit[Immutable change audit]
    Auth --> PG[(PostgreSQL)]
    Tickets --> PG
    Conversations --> PG
    Audit --> PG
```

## Tenancy and authorization

`Organization` is the tenant boundary and `Membership` is the only source of role truth. Tickets carry an organization and requester. Query visibility handles users with different roles in different organizations: staff organization IDs produce full tenant visibility, while requester organization IDs are paired with `requester=user`. Object lookup happens against this filtered queryset, not against an unscoped primary-key lookup.

The frontend sends an organization slug only as a requested scope. The server resolves it through the session user’s membership. Related writes are checked too: the assignee must have an owner or agent membership in the ticket’s organization, and commenters must belong to that organization.

## Query design

- Ticket lists and exports use `select_related` for organization, requester, and assignee.
- Conversation and audit endpoints use `select_related("author")`/`select_related("actor")`.
- Compound indexes serve tenant/status inbox queries, requester ownership, assignee workload, and SLA scans.
- Metrics use filtered PostgreSQL aggregates rather than loading tickets into Python.
- Pagination defaults to 20 and is capped at 100. Search uses database `icontains`; this is deliberately simple for a portfolio-sized deployment.

## Transactions and state

Ticket updates, conversation writes that may establish the first response, and membership owner changes use `transaction.atomic()` with row locks. Status follows `new → triaged → in_progress → resolved → closed`; resolved tickets may return to `in_progress`. Assignment, priority, and status changes create audit rows in the same transaction.

The SLA is 24/7 calendar time: urgent 1 hour, high 4 hours, normal 12 hours, low 24 hours. Nights, weekends, and holidays count. A ticket becomes overdue strictly after the deadline and only until the first staff reply (resolved/closed tickets are also excluded).

## Tradeoffs

- Django’s built-in user model and sessions keep the design small; production SSO and invitations would be later modules.
- Search is portable and adequate at this scale. PostgreSQL full-text search or trigram indexes would be the next step for large datasets.
- Audit rows cover the required fields, not every edit, and are application-immutable rather than cryptographically tamper-evident.
- Metrics are live aggregates. A high-volume installation would introduce cached rollups without changing the ticket write model.

