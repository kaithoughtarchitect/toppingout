# Raw sources: read the wiki first

You're inside the raw material. It's unedited official docs plus the `deepagents` package source (the version in `../wiki/versions.md`). Both are fetched by `python ../scripts/setup_sources.py`, not shipped with Topping Out. Default searches skip this folder (see `../.ignore`); come here only by explicit path, from a wiki page's `## Sources` section.

- **`package/` is the ground truth.** Signatures, defaults and behaviour here win over any doc.
- **`docs/` contains stale examples that break in 0.7.** The known ones:
  - `backend=lambda rt: …` and `StateBackend(rt)` / `StoreBackend(rt, …)`: backend factories were removed, so these raise `TypeError`.
  - `StoreBackend()` with no `namespace=`: the namespace is required, as a keyword.
  - The README, `overview.md`, `products.md` and the tutorials describe planning (`write_todos`) as on by default. Since 0.7.0 it needs `TodoListMiddleware()`.
  - `task(name=…, task=…)`: the real arguments are `description` and `subagent_type`.
  - `backends.md` still says that leaving out `StoreBackend`'s namespace falls back to the `assistant_id`; there is no such default.
  - The `backends.md` migration note says the factory pattern still works with a deprecation warning; it raises `TypeError`.
  - The content-builder tutorial pins `deepagents>=0.3.5,<0.4.0`, which is stale.
  - Blob offload docs say to set `artifacts_root` on the middleware; `FilesystemMiddleware` has no such argument (use `CompositeBackend(artifacts_root=...)`).
  - The customization docs say a `FilesystemMiddleware` you pass in `middleware=` won't inherit the agent's `permissions=`; since 0.7.31 it does, and different rules raise `ValueError`.
  - The frontend sandbox page passes `backend=lambda _runtime: …` and calls `LangSmithSandbox.create()`: the first raises `TypeError`, the second does not exist.
  - `stream_events(..., version="v3")` (in `event-streaming.md`, and in older copies of most pages) is deprecated; use `stream(..., version="v2")` as the current pages do.
  - The `glob` tool description in the package says `*.env` matches `.env`; `FilesystemBackend` did not in a probe (wcmatch 13.0.2). Name dot-files exactly.
  - Managed: the HTTP channel `parse` example calls `uuid.UUID` without `import uuid`.
- Before copying any doc example, check `../wiki/anti.md` and the matching wiki page's `## Gotchas`.
- Don't edit anything here. Refresh with `python ../scripts/fetch_docs.py` (docs) or `python ../scripts/setup_sources.py --version <v>` (a new package).
