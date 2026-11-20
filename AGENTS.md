<!-- hub:begin v1 -->
## Command centre continuity

This project is `crew` in Luke's master hub. Open this canonical root for new chats.

- At session start run `hub inbox` (the SessionStart hook may supply it), then read
  `HUB_STATE.json` and the native status/task sources it names. Cached inboxes are dated;
  an unavailable host or changed source is not proof the saved state is current.
- After each meaningful milestone, a change of plan, and before ending: update the native
  status and task records, then run `hub checkpoint --now "<supported state>" --next
  "<concrete action>" --state active|paused|dormant|done --source STATUS.md` (only include
  sources that exist). Preserve this project's declared task authority with
  `--task-authority "<authority>"`. Verify the command's result; offline checkpoints stay
  local and `hub sync-state` or the scheduled collector retries them.
- `hub task` lists the master tasks. For hub-owned personal tasks use stable slugs:
  `hub task <slug> --title "<action>"` creates/updates without resetting completion;
  `hub task <slug> --state done` completes; `--state open` explicitly reopens.
  Native repo task registries remain authoritative for implementation work. Update them
  with their own tools; link them in the checkpoint. Do not invent completion or infer it
  from commits, passing tests, an installed feature, or an previous assistant report.
- Apply answers/requests from Luke within their scope, record durable decisions in the
  project, then `hub ack <id> --note "<evidence or task ref>"`. Ask once with `hub ask` or
  `hub delegate` when a human decision/action is actually required; continue unblocked work.
- Preserve paused jobs, private reach, source histories and active edits. Checkpoint syncing
  does not authorise model runs, deployment, publication, purchases or changing permissions.
- Basic Memory holds durable decisions/locations, updated in the existing relevant note
  after Luke agrees. Mutable task/status truth belongs here and in the hub, not in memory.
- Never include secrets, account logins or transcript contents in state sources or hub items.
<!-- hub:end -->
