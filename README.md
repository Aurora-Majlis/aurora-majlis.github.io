# Aurora Majlis website

Source of [auroramajlis.com](https://auroramajlis.com), published with GitHub Pages.

- `site/`: the website itself. This folder is what gets published.
- `docs/SITE-GUIDE.md`: how the site is built, page map for all four languages,
  image and layout rules. **Read this before changing anything.**
- `tools/`: validation (`validate_site.py`) and image preparation (`process_images.py`).
- `.github/workflows/`: validation, PR previews and deployment.

## Making a change

1. Create a branch, change files in `site/`, open a pull request to `main`.
2. Check the preview linked in the PR (`/pr-preview/pr-<number>/`).
3. Merge when **Validate site** is green. The live site updates a minute or two later.

Direct pushes to `main` are blocked.
