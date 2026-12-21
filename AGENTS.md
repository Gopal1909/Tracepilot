# TracePilot project workflow

- After each completed development task, automatically commit and push the verified changes to `team-progress` unless the user explicitly instructs otherwise. The user's teammate needs to see ongoing development.
- Fetch the current branch first and preserve legitimate local work and teammate contributions. Never force-push or overwrite another contributor's work. If the branch advances, incorporate the changes safely and verify again before publishing.
- Use the repository owner's GitHub no-reply address `161060543+Gopal1909@users.noreply.github.com` for both author and committer of new project commits. Verify both fields before pushing.
- Before every push, review all outgoing changes, commit metadata and filenames for credentials, personal information and sensitive content. Never upload API keys, secrets, caches, temporary files, private evaluation answers or unnecessary generated outputs.
- Never modify or merge into `main` without the user's approval. Preserve `phase-2b` as a checkpoint.
- Verify every push against the live remote branch and provide the GitHub commit link. If publication fails, report the actual blocker.
