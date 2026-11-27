# Setting up your GitHub profile README

## 1. Create the special repository
1. On GitHub, create a new **public** repository named **exactly your username** (GitHub will say "you found a secret!").
   Leave "Add a README" unticked — you'll upload this one.
2. Upload everything in this folder **except this SETUP.md** (it's fine to keep it, it just won't show on your profile):
   `README.md`, `profile.json`, `assets/`, `scripts/`, `.github/`.
   - With git: `git init`, `git add .`, `git commit -m "Profile README"`, then follow GitHub's "push an existing repository" commands.
   - The `.github` folder is hidden in File Explorer; using git avoids missing it.

## 2. Fill in your details
- **`README.md`** — replace every `[bracketed placeholder]` (links, Currently, Experience, Wins, Stack).
- **`assets/banner.svg`** — the name and tagline are at the bottom of the file under "Edit your text here".
- **`profile.json`**
  - `username`: your GitHub username (optional when the Action runs — it fills this in automatically).
  - `featured`: repo names to show as cards, e.g. `["my-best-project", "another-one"]`. Leave empty to use your most-starred repos.
  - `featured_count` / `latest_count`: how many cards and "Latest work" rows to show.
  - `exclude`: repo names to never show.

## 3. Let the Action build the cards
- Pushing a change to `profile.json` or `scripts/` runs it automatically; it also runs every day.
- To run it by hand: **Actions** tab → **Refresh profile cards** → **Run workflow**.
- If the Action fails with a permissions error when pushing: repo **Settings → Actions → General → Workflow permissions → Read and write permissions**.

## Previewing locally
```
python scripts/build.py --offline          # placeholder cards, no network
python scripts/build.py --user your-name   # your real repos
```
Note: `--offline` writes placeholder cards/rows into README.md. Run it once without `--offline` (or let the Action run) before you're done.

## Notes
- The banner and cards are animated SVGs (CSS animations — GitHub strips scripts but keeps these). They hold still for visitors who have "reduce motion" turned on.
- Section headings use plain Unicode symbols (î, ĵ, v⃗) — GitHub does not render math inside headings.
