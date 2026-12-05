# Install

Copy the contents of this folder into the root of `ahbabahsb01-bot` and commit them to the default branch:

- `README.md`
- `.github/workflows/featured-work.yml`
- `.github/workflows/snake.yml`
- `scripts/update_featured.py`
- `assets/profile-header.gif`
- `assets/terminal-loop.gif`

Then open **Settings → Actions → General → Workflow permissions** and allow read/write repository permissions if the repository currently restricts the default `GITHUB_TOKEN`. The workflows declare `contents: write`; no personal access token or extra secret is required.

Run **Actions → Refresh Featured Work → Run workflow** once to populate the cards immediately. It then refreshes every Monday at 09:17 WIB. The snake workflow runs daily at 09:23 WIB; the snake image appears after its first successful run.

## Featured Work criteria

Edit the environment values in `.github/workflows/featured-work.yml`:

- `FEATURED_SORT: stars` — most stars first (tie-break: forks, then latest push).
- `FEATURED_SORT: forks` — most forks first.
- `FEATURED_SORT: updated` — most recently pushed first.
- `FEATURED_SORT: created` — newest repositories first.
- `FEATURED_LIMIT: "4"` — number of cards, up to 12.
- `FEATURED_MIN_STARS: "1"` — require at least one star; default `0` includes all eligible repositories.
- `FEATURED_LANGUAGES: "Rust,C++"` — optional primary-language allow-list. Leave blank for all languages.
- `FEATURED_EXCLUDE: "repo-one,repo-two"` — optional extra exclusions.

Forks, archived repositories, disabled repositories, private repositories, and the README repository itself are always excluded.
