# autofix-demo-app

Demo FastAPI consumer of `autofix-demo-lib`.

Contains a deliberate bug: calls `lib.get_user_by_id()` which was renamed to `lib.fetch_user()` in demo-lib v2.0.0.

AutoFix will detect this via the `library_breaking_change` triage category and open PRs in both repos.
