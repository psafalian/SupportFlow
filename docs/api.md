# API guide

Interactive OpenAPI documentation is at `http://localhost:8000/api/docs/`; raw OpenAPI is at `/api/schema/`.

Authentication uses the Django session cookie. First request `GET /api/auth/csrf/`; send the `csrftoken` cookie value as `X-CSRFToken` on `POST`, `PATCH`, and `DELETE`.

```bash
curl -c cookies.txt http://localhost:8000/api/auth/csrf/
TOKEN=$(awk '/csrftoken/ {print $7}' cookies.txt)
curl -b cookies.txt -c cookies.txt -H "X-CSRFToken: $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"acme.agent@example.com","password":"SupportFlow!Demo1"}' \
  http://localhost:8000/api/auth/login/
```

## Main endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/auth/me/` | User and server-derived organization roles |
| GET | `/api/tickets/?organization=acme` | Scoped, paginated inbox |
| POST | `/api/tickets/` | Requester opens own ticket |
| GET/PATCH | `/api/tickets/{id}/` | Read or staff update |
| GET/POST | `/api/tickets/{id}/entries/` | Filtered conversation/add entry |
| GET | `/api/tickets/{id}/audit/` | Staff audit timeline |
| GET | `/api/tickets/export/?organization=acme` | Permission-scoped CSV |
| GET | `/api/metrics/?organization=acme` | Live scoped metrics |
| GET/POST | `/api/organizations/{slug}/members/` | Owner membership management |
| PATCH/DELETE | `/api/organizations/{slug}/members/{user_id}/` | Owner role/removal actions |

Inbox parameters include `search`, `page`, `page_size`, `status`, `priority`, `category`, `assignee`, `overdue`, and `ordering`. Allowed ordering fields are `created_at`, `updated_at`, `priority`, `status`, and `first_response_due_at`; prefix with `-` for descending.

```bash
curl -b cookies.txt \
  'http://localhost:8000/api/tickets/?organization=acme&status=in_progress&ordering=first_response_due_at'
```

Errors use `{"error":{"status":400,"details":...}}`. Cross-organization object access normally returns `404`.

