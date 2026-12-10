# Docs are edited only in git

Docs are created and changed only in the private `cozitopia-docs` git repository, which a sync copies into Supabase. The app only reads Docs and lets users leave Comments, which are later read from the git side and turned into Doc changes. In-app editing was rejected: it needs a GitHub token or a two-way merge between git and Supabase, while git gives history, review and agent-written Docs at no cost.
