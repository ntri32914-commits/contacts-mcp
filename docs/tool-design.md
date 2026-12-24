# Contact tools

## Tools

| Tool | Input | Output | Hints |
|---|---|---|---|
| `contacts_search` | `query`, `limit` = 10 (1–50) | `total`, `contacts` | read-only |
| `contacts_list_groups` | none | `name`, `contact_count` per group | read-only |
| `contacts_add` | `name`, `phone`, `group_name` | the new contact | |
| `contacts_update_phone` | `contact_id`, `new_phone` | `id`, `name`, `old_phone`, `new_phone` | destructive, idempotent |
| `contacts_delete_by_group` | `group_name`, `confirmed_ids` (optional) | `deleted`, `contacts` | destructive |

A contact is `id`, `name`, `phone`, `group`. Phones must match `^[0-9]{10}$`.

## When to use

- `contacts_search`: the user names a person. Accents matter: "Binh" does not match "Bình".
- `contacts_list_groups`: compare group sizes, or find a group's exact name.
- `contacts_add`: new people only, not for changing a number.
- `contacts_update_phone`: search first to get the id. Several matches: ask the user which one.
- `contacts_delete_by_group`: call without `confirmed_ids` to preview, then again with the ids the user approved. The group is kept.

## Errors

Raise `ToolError`, never return an error string.

| Case | Message |
|---|---|
| Unknown group | No group named "Work". Existing groups: Family, Job. |
| Unknown contact | No contact with id 99. Call contacts_search to find the right id. |
| Duplicate phone | Phone 0912345678 belongs to another contact. Ask the user for a different number. |
| Id not in the group | Ids 7 are not in group "Gym". Nothing was deleted. Preview again. |

## Decisions

- **Group by name, contact by id.** Group names are unique; people's names are not.
- **Delete needs approved ids, not a yes or a count.** Someone added while waiting for approval is not deleted.
- **Preview is not a lock.** The agent can still fill in ids itself, so the host must ask the user before running it.
- **Changes are saved with `source="agent"`**, so the web page shows what the AI edited.

## Test requests

1. "What is An's number?" → search
2. "Change Bình's number to 0933333333" → search, update
3. "Add Chi, 0987654321, to the work group" → list groups, add to "Job"
4. "Which group has the most people?" → list groups
5. "Delete all contacts in the gym group" → preview, ask, delete
