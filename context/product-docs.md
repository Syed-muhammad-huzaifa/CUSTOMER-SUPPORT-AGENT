# FlowForge Product Documentation – Official Support Knowledge Base
Last updated: February 2026

This is the canonical source of truth for all product-related answers.  
The Customer Success AI agent **must only use information that appears in this document**.  
If the answer is not clearly covered here → escalate with reason "information_not_found_in_docs" after at most two search attempts.

## 1. General Overview

FlowForge is a modern, fast, collaborative software development & project management platform built for product, engineering, and design teams.

Core principles:
- Keyboard-first → most actions reachable in <2 keystrokes
- Real-time multiplayer editing (multiple people editing same item simultaneously)
- Clean, minimalist UI with dark/light mode
- Full feature parity between web, macOS, Windows, iOS, Android
- Strong focus on developer workflows (GitHub/GitLab integration, commit linking, etc.)

## 2. Core Objects

### Workspaces
- Top-level container (one company / org usually = one workspace)
- Can invite unlimited members (seats count toward plan limit)
- Can create multiple projects inside a workspace

### Projects
- A project is a container for issues/tasks (similar to a board/repo)
- Visibility: private (workspace members only) or shared (with guests)
- Customizable: status workflows, custom fields, labels, automations

### Issues / Tasks
- Fields: title (required), description (Markdown + attachments), assignees, due date, status, priority (Low/Medium/High/Urgent), labels, custom fields
- Sub-issues (nested up to 5 levels)
- Comments with @mentions, reactions, threaded replies
- Activity log (who did what, when)
- Relations: blocks / depends-on / duplicates / relates-to

### Views
- List (default) – filter, group, sort
- Board (Kanban) – drag-drop between columns
- Calendar – shows due dates
- Timeline – Gantt-style dependencies & dates
- Table – spreadsheet-like editing
- Mind Map – visual hierarchy

## 3. Key Features & How-To Guides

### Creating Issues

**How do I create a new issue/task?**
Press `c` anywhere → type title → Enter.
To open details immediately: `c` then `e`.

**How do I create a sub-issue?**
Open parent issue → click "Add sub-issue" or press `Tab` while editing title.

### Assigning and Scheduling

**How do I assign people?**
Type `@` → select from dropdown (supports multiple assignees).

**How do I set due date or start date?**
Select issue → press `d` or click calendar icon → pick date/time.

### Labels and Tags

**How do I add labels?**
Type `#` in title/description or use Labels field → create or pick existing.

### Linking Issues

**How do I link issues (dependencies)?**
In issue view → Relations section → "Add relation" → choose type (blocks / depends on / duplicates / related)

### Collaboration & Notifications

**How does real-time editing work?**  
Multiple users can edit description, comments, custom fields simultaneously — cursors show who is typing where.

**How do I mention someone?**  
Type `@` → select person → they get in-app + email + Slack/Teams notification (if integrated).

**How do I share a project with external clients/guests?**  
Project settings → Share → set role (Can view / Can comment) → generate link or invite by email.  
Guests cannot see other projects or change settings.

### Integrations

**GitHub / GitLab**  
Connect in workspace settings → paste personal access token or OAuth.  
Features:  
- Link commits/PRs by mentioning issue ID (e.g. FG-123)  
- Auto-close issues on merge (configurable)  
- Show PR status in issue view

**Slack / Microsoft Teams**  
Install app → choose channels → receive notifications for:  
- assignment, due date approaching, mentions, status change, comments

**Google Calendar / Outlook**  
Two-way sync for issues with due dates (enable in integrations)

**Zapier / Make / n8n**  
Triggers: issue created, status changed, comment added  
Actions: create issue, update field, post message, etc.

### Custom Fields & Automations

**How do I add a custom field?**  
Project settings → Fields → Add field (types: text, number, date, single-select, multi-select, checkbox, formula, person, URL, etc.)

**Can I create calculated / formula fields?**  
Yes. Examples:  
- `sum(sub_issues.estimate_hours)`  
- `if(status == "Done", 100, 0)`  
- `estimate_hours * hourly_rate`

**How do I set up simple automations?**  
Project settings → Automations → Create rule  
Examples:  
- When status → Done → set completed date  
- When priority → Urgent → notify #dev-ops channel  
- When label added "security" → assign to security team

## 4. Mobile & Desktop Apps

- Native apps for iOS, Android, macOS, Windows  
- Offline support: create/edit issues offline → sync when reconnected  
- Push notifications for assignments, mentions, due dates

## 5. Common Questions & Answers

**How do I reset my password?**  
Go to https://flowforge.app/login → "Forgot password" → follow email instructions.

**How do I export data?**  
Project settings → Export → choose CSV, JSON or Markdown.

**How do I delete an issue or project?**  
Select → `…` menu → Delete. Items go to trash (recoverable for 30 days).

**Can I bulk edit issues?**  
Yes. Select multiple issues (Shift-click or Ctrl/Cmd-click) → bulk actions bar appears at bottom.

**How do I customize columns in Board view?**  
Board settings → Columns → add/remove/rename statuses.

**What file types can I attach?**  
Images (png/jpg/gif), PDFs, documents, code files.  
Limit: 50 MB per file, 500 MB total per issue.

## 6. Limitations & Guardrails (Important – Do NOT promise anything listed here)

- No built-in time-tracking reports on Free/Starter plans  
- No portfolio / multi-project roadmap view (planned, no ETA)  
- No on-premise / self-hosted option  
- No native invoicing, billing, or OKR modules  
- No advanced enterprise features (SCIM, audit logs, dedicated support) on lower tiers  
- No public roadmap or feature voting portal yet

## 7. Strict Agent Rules (MUST follow)

- NEVER discuss pricing, plans, upgrades, trials, discounts, billing  
- NEVER mention competitors (Linear, Jira, Asana, Monday, ClickUp, Notion, Trello, etc.)  
- NEVER promise upcoming features, ETAs, or "soon"  
- NEVER give legal, compliance, privacy policy, or data deletion advice  
- If question is not answered by this document → escalate after 2 searches  
- If user becomes angry / abusive → show empathy once, then escalate

End of Product Documentation