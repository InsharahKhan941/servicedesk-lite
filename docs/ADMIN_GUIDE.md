# Administration and reporting guide (Phase 5)

Everything here is under **`/admin`**, which is for **SDL-Admins** only. Every change is validated on the server and written to the append-only **audit log** with its old and new values. Nothing is ever deleted: teams and categories are **deactivated**, so old tickets keep their group, category and engineer.

| Page | What you can do |
|---|---|
| **Dashboard** | Ticket figures (total, open, unassigned, overdue, closed), users by role, configuration health (for example groups without members), sign-in and security counters, recent admin changes and audit events. Every card is a link. |
| **Reports** | The figures for 7 / 30 / 90 days or all time: totals, open/resolved/closed, overdue, SLA met %, tickets by priority, state, category and assignment group, engineer workload, and the overdue list. **Export CSV** downloads one row per ticket. |
| **Overdue Tickets** | The agent list filtered to *past resolution SLA* (open tickets whose resolve-by time has passed), oldest first |
| **Users** | AD users with search (name, user name, email, department) and filters (role, status, department), plus open tickets raised and assigned. The profile shows department, roles, status, groups, tickets, account history and audit events. **Refresh from AD** (one user, by objectGUID) and **Revoke sessions** are on the profile. Synchronizing all users is under **Users → Directory Synchronization**. |
| **Directory Synchronization** (under Users) | Reads every member of the SDL groups (nested groups included) from AD with the read-only service account and creates, updates, disables or removes roles by objectGUID. Shows the last successful run, the next automatic run, the run history and each run's details (new, updated, disabled, role changes, conflicts, errors). **Sync Now** runs it immediately; *Run automatically* and the interval (5–1440 minutes, default 15) control the schedule. A run that can't read AD completely changes nothing; a run where many active users would lose access is blocked until you tick **Confirm a large removal**. |
| **Teams & Members** | Create and rename assignment groups, edit descriptions, activate or deactivate them, add or remove IT staff, and see each group's members, workload and open tickets |
| **Categories** | Create and edit categories, set the default assignment group and the display order, and activate or deactivate them |
| **SLA Policies** | Edit the response and resolution targets (in hours), names and active flag for P1–P4, and see the open and overdue counts per priority |
| **Roles & AD Groups** | Change which AD group grants each of the three fixed roles |
| **Audit Log** | Search by event (including `admin.*` for every administrative change), outcome, user and date |
| **Account History** | Search every user's account changes: AD attributes, enabled, roles, team membership, sessions |
| **Ticket Field Changes** | Search every ticket's state, assignment, priority, category, resolution and attachment changes |

## Rules the console enforces

**Assignment groups**
- A group can only be **deactivated** when none of its tickets is still unclosed, and it isn't the default group of an active category. The page tells you what to move first.
- An inactive group can't receive new tickets or members. It stays on old tickets, and *Show: All* lists it.
- **Removing a member** returns their **open** tickets in that group to the group queue (unassigned, *Assigned* → *New*, recorded in the history).
  - **Resolved and closed tickets keep the engineer who worked on them**: the membership is retired, not deleted (migration 0002).
  - If a requester later reopens such a ticket, it goes back to the group queue.
  - Adding the person again re-activates the same membership.
- Only enabled users with the IT Agent or Administrator role can be members, and tickets can only be assigned to **active** members of the ticket's group.

**Categories**
- Changing the default group or deactivating a category affects **new tickets only**.
- Inactive categories disappear from the new-ticket form (a forged request is refused), but existing tickets keep and still display them.

**SLA policies**
- **SLA** uses a 24 × 7 clock: targets are measured from when the ticket is raised, with no business hours or calendars.
- New targets apply to new tickets and to tickets whose priority changes. Existing due dates are **not** recalculated.
- An inactive policy means new tickets of that priority get no due dates.

**Role mapping**
- The three roles (Employee, IT Agent, Administrator) are fixed.
- Only the AD group name behind each role can change. Use the group's name (CN or sAMAccountName), not a DN.
- Each role needs its own group.
- People get the change at their next sign-in, at the next revalidation (`AUTHZ_REVALIDATE_MINUTES`), or at the next directory synchronization (automatic, or **Sync Now** under Users → Directory Synchronization).
- If you change the Administrator group, make sure you're a member of the new one first.

## Audit events written by the console

| Event | When |
|---|---|
| `admin.team_created` / `admin.team_updated` | Group created / renamed, re-described, activated or deactivated |
| `admin.team_member_added` / `admin.team_member_removed` | Membership changed (including the number of tickets returned to the queue) |
| `admin.category_created` / `admin.category_updated` | Category changes (old → new for each field, including the default group) |
| `admin.sla_updated` | SLA targets, name or active flag |
| `admin.role_mapping_updated` | AD group for a role |
| `admin.report_exported` | CSV export (and its period) |

Team membership changes also appear in the user's **account history**. The history and audit tables are append-only, enforced by database triggers and by the `sdl_app` grants.

## Report definitions

- **Period:** tickets **raised** in the chosen window. *Overdue* is always the current state.
- **Open:** New, Assigned, In Progress, On Hold or Reopened. **Resolved** tickets await the requester's confirmation; **Closed** tickets are finished.
- **Overdue:** open now, and the resolution target has passed.
- **Met SLA:** the share of resolved tickets that were resolved by their resolution target (tickets without targets aren't counted).
- **Engineer workload:** by the ticket's assigned engineer, meaning who holds it now, or who held it when it was resolved.
  - *Open*, *Overdue* and *Resolved / closed* are counts.
  - *Avg. time to resolve* runs from the ticket being raised to it being resolved.
  - Active team members with no tickets are listed with zeros.
- **Clicking** a figure opens the matching ticket list. Lists show all current tickets, not only the chosen period.
- **CSV:** UTF-8 with a byte-order mark (opens correctly in Excel), times in UTC. Cells that start with `= + - @` are prefixed with `'` so spreadsheets don't run them as formulas.
