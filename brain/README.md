# Brain Store (OpenClaw)

This folder is a structured "brain tree" inside your OpenClaw workspace.

Layout
- `brain/nodes/`   long-term, curated nodes (durable)
- `brain/scratch/` short-term notes (TTL; promote if they prove durable)
- `brain/_state/`  plugin-managed state (hits, GC timestamps)
- `brain/archive/` archived scratch nodes (not indexed)

Why Markdown?
- OpenClaw's memory indexer searches Markdown (and can be pointed at extra paths).
- Keeping nodes as Markdown keeps them readable, greppable, and versionable.

Node format
- One node = one `.md` file.
- Use YAML frontmatter for metadata.

Recommended frontmatter fields
- `id`: stable node id (usually matches the file path under `brain/nodes/` without `.md`)
- `title`: human-friendly title
- `kind`: `Decision` | `Preference` | `Fact` | `Procedure` | `Map` | `Glossary` | `State`
- `status`: `active` | `deprecated` | `draft`
- `scope`: `general` or a project key (example: `tokenlight`)
- `tags`: list of keywords
- `updated_at`: ISO timestamp
- `last_verified_at`: ISO timestamp (optional)
- `confidence`: 0..1 (optional)
- `links`: list of `{ type, to }` edges (optional)
- `supersedes` / `superseded_by`: list of node ids (optional)
- `sources`: short provenance notes (optional)

Conventions
- Prefer many small nodes over one giant file.
- Don't store secrets or credentials.
- When something changes, avoid silent overwrites: deprecate/supersede instead.

Auto-promotion
- The `brain-autorecall` plugin can promote `brain/scratch/**` -> `brain/nodes/**` automatically
  once a scratch node is recalled/injected enough times.
