# Permission matrix

All decisions use the authenticated Django session and the membership stored in the database. Organization IDs, requester IDs, and role values sent by a browser are never treated as authority. An inaccessible organization or ticket returns `404` where practical to reduce resource enumeration.

| Action | Owner | Agent | Requester |
|---|---:|---:|---:|
| View organization dashboard | All organization tickets | All organization tickets | Own tickets only |
| List/search/export tickets | All organization tickets | All organization tickets | Own tickets only |
| View ticket | Any in organization | Any in organization | Own only |
| Open customer ticket | No | No | Yes, always as self |
| Change status/priority/category/content | Yes | Yes | No |
| Assign/unassign ticket | Yes, same-org staff only | Yes, same-org staff only | No |
| Add customer-visible reply | Yes | Yes | Own tickets |
| Add/view internal note | Yes | Yes | Never |
| View assignment/status/priority audit | Yes | Yes | No |
| View eligible assignees | Yes | Yes | No |
| View/manage memberships | Yes | No | No |

Enforcement points:

- `visible_tickets()` constructs a role-aware queryset and is reused for list, detail, nested entries, audit, and CSV export.
- `organization_for_member()` resolves organization slugs through the authenticated user’s memberships.
- Ticket services lock rows in transactions, re-check the actor’s membership, validate related assignees, and write audit events with the change.
- Requester entry queries include `kind=reply`; internal notes are filtered before serialization. Requesters also cannot create the `internal_note` kind.
- Metrics independently apply the same organization membership and requester ownership rule.
- The database must retain one owner; demotion/removal locks owner memberships before counting.

