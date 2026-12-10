# cozitopia CLI

`cozitopia` creates, checks and syncs the Docs of a `cozitopia-docs` git repository to Supabase and reads Comments and app Tags. Install with `uv tool install ./cli`, then run `cozitopia --help` inside a `cozitopia-docs` checkout (Supabase commands read `SUPABASE_URL` and `SUPABASE_SECRET_KEY` from its `secrets.env`).
Run the tests with `cd cli && uv run pytest`.
