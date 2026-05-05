---
name: git-commit-push
description: >-
  Guides review, staging, Conventional Commit messages, commit, and push. Use
  when the user wants to commit, push, publish a branch, or finish local git
  changes safely.
---

# Git commit and push

## Goal

Take the working tree from “changes exist” to “commit on remote” with review, a
consistent message, and safe push behavior.

## When to use

- User asks to commit, push, or sync with `origin`
- User is done with a task and wants changes published
- User asks for commit message help before pushing

## Workflow (do not skip steps)

### 1. Inspect state

Run (or equivalent) until the picture is clear:

```bash
git status -sb
git diff --stat
git diff --cached --stat
```

If there is nothing to commit (clean tree, nothing staged worth keeping), say so
and stop.

### 2. Sensitive content check (mandatory)

Before staging or committing, scan **staged and unstaged** diffs for secrets and
credentials. If anything looks real (not a placeholder or test fixture), **stop**
and list file + pattern; do not commit until the user confirms.

Flag examples: API keys (`sk-`, `AKIA`), GitHub tokens (`ghp_`, `github_pat_`),
`BEGIN PRIVATE KEY`, user:password in URLs, obvious production connection strings.

### 3. Stage intentionally

- Prefer `git add -p` or explicit paths when the change set is mixed.
- Do not stage unrelated files unless the user asks.

### 4. Draft the commit message (Conventional Commits)

Use this shape:

```text
<type>(<scope>): <imperative summary under ~72 chars>

<body: what and why, wrap ~72 chars>

<footer: tickets if any>
```

**Types:** `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `ci`,
`build`, `style` — pick from the actual diff.

**Scope:** primary module or area (directory name is fine); omit if truly
repo-wide.

**Match local style:** skim `git log --oneline -15` and align tone and scope
habits with this repo.

**Tickets (if user provides):**

- GitHub: `Fixes #42` / `Closes #42` only when the change fully resolves the
  issue; otherwise reference `#42` without a closing keyword.
- Jira-style keys: put `PROJ-1234` in the footer.

Present the full message in a fenced block and **ask for confirmation** before
running `git commit`.

### 5. Commit

After confirmation, commit with a heredoc so the body is preserved:

```bash
git commit -m "$(cat <<'EOF'
<type>(<scope>): <subject>

<body lines>

<footer>
EOF
)"
```
Don't add Co-authored-by: Cursor <cursoragent@cursor.com>
Then verify: `git status -sb` and show the new commit hash (short form).

### 6. Push

Only push when the user wants the branch on the remote.

```bash
git rev-parse --abbrev-ref @{upstream} 2>/dev/null || true
```

- If **no upstream:** `git push -u origin "$(git branch --show-current)"`
- If **upstream exists:** `git push`

**Never** `git push --force` to a shared default branch (`main` / `master`).
Force-with-lease or force only if the user explicitly requests it after a clear
warning about rewriting shared history.

### 7. Output for the user

End with:

1. Checklist of what was done (staged → committed → pushed or not).
2. Exact commands you ran or recommend for any remaining step (e.g. open PR).

## Out of scope unless asked

- Opening PRs, editing `CHANGELOG.md`, or release tagging — only if the user
  explicitly requests those next steps.
