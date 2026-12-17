# Reliable Playground packaging

Every task directory is both the `--outputs` root and the one explicit native Skill. Package it with automatic trace discovery disabled so unrelated Skill paths from a long multi-task session cannot enter the bundle:

```sh
playground submit --challenge-id CHALLENGE \
  --outputs TASK_DIRECTORY \
  --skill TASK_DIRECTORY \
  --no-auto-skills \
  --trace REAL_NATIVE_TRACE \
  --model gpt-5 --harness codex \
  --bundle-out bundle.zip --dry-run
```

Before any upload, inspect `submission.json` and require:

- `skills.manifest` equals `skills/manifest.json`;
- `skills.count` equals `1`;
- the sole Skill name/path belongs to the target task;
- `outputs/` contains `SKILL.md`, `SUBMISSION.md`, and `GITHUB_URL.txt`;
- no binary or credential file appears in the Skill package.

For an existing `evaluation_error` attempt, build the corrected bundle first and use the CLI's `--attempt-id ... --bundle ...` retry form. Do not create a duplicate attempt. A normally scored attempt or organizer-managed regrade is not retried this way.
