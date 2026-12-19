# Site guide – auroramajlis.com

Reference for anyone changing the website, people and the Majlis agent alike.

## How the site works

- Plain static HTML/CSS/JS, originally exported from Webflow. There is no CMS and
  no build step: **the files in `site/` are the website.** This repository is the
  only source of truth; the site is no longer edited in Webflow.
- `site/` is published to GitHub Pages when a pull request is merged into `main`
  (workflow "Deploy site").
- Every pull request gets a preview at `/pr-preview/pr-<number>/` on the Pages site,
  e.g. `https://aurora-majlis.github.io/pr-preview/pr-12/about`.
  The preview is ready when the check **PR preview** is green, and a comment on the PR
  links to it. It is removed when the PR is closed.
- **Validate site** must be green before a PR can be merged. Run it locally with
  `python tools/validate_site.py --changed-since origin/main`.
- Nothing can be pushed straight to `main`; every change goes through a pull request.

## Pages and languages

Every page exists in four languages. A change of text usually belongs in all four
(ask first). Links between pages leave out `.html` (`href="about"`).

| English (`site/`) | French (`site/fr/`) | Spanish (`site/es/`) | Arabic (`site/ar/`) |
|---|---|---|---|
| `index.html` (Home) | `accueil.html` | `inicio.html` | `lry-ysy.html` |
| `about.html` | `a-propos.html` | `sobre-nosotros.html` | `mn-nhn.html` |
| `experiences.html` | `experiences.html` | `experiencias.html` | `ltjrb.html` |
| `france.html` | `france.html` | `francia.html` | `frns.html` |
| `corporate.html` | `offres-entreprises.html` | `corporativo.html` | `mltqyt-lshrkt.html` |
| `contact.html` | `contact.html` | `contacto.html` | `tsl-bn.html` |
| `privacy-policy.html` | `politique-de-confidentialite.html` | `politica-de-privacidad.html` | `sys-lkhswsy.html` |

Also: `404.html` (page not found), `sitemap.xml`, `robots.txt`.

Things to know:

- Pages in `fr/`, `es/` and `ar/` are one folder down: they refer to shared files as
  `../images/...`, `../css/...`, `../js/...`. English pages use `images/...`.
- Every page has `lang="en"` and the Arabic pages are laid out left-to-right, as on the
  original site. Leave this as it is unless asked.
- The page title (`<title>`), `description`, `og:` and `twitter:` meta tags at the top
  of each page are what Google and link previews show; keep them in the page's language.
- The navigation menu, the language switcher and the footer are copied into **every**
  page (no shared template). A change to them means changing all 29 pages.

## Layout and code

- Styles: `site/css/aurora-majlis.css` (the site), `components.css` and `normalize.css`
  (Webflow base, do not edit), `fonts.css` (self-hosted font).
- `site/js/aurora-majlis.js` is Webflow's runtime (menu, animations, lightbox
  galleries). Do not edit it.
- `data-w-id="…"` attributes link elements to animations. Never remove, change or
  duplicate them; when copying a block, remove `data-w-id` and inline `style="…opacity:0…"`
  from the copy, or it may stay invisible.
- For layout changes, reuse existing classes and patterns from other pages before
  writing new CSS. Keep changes small and local.
- Photo galleries (lightbox, e.g. on Experiences) are defined by
  `<script type="application/json" class="w-json">` blocks: each image is an item with
  a `"url"`. Keep the JSON valid.

## Images

- New photos are prepared with `tools/process_images.py` (needs Pillow):
  ```
  python tools/process_images.py photo.jpg --name lake-cabin-winter
  ```
  It removes all metadata (EXIF/GPS), turns the photo the right way up, saves WebP at
  most 2000 px wide plus smaller copies (`-p-500`, `-p-800`, `-p-1080`, `-p-1600`) in
  `site/images/`, and prints the `src`, `srcset` and `sizes` to use.
- Validation rejects new images that are not WebP/SVG, are wider than 2000 px, larger
  than 1.5 MB or still contain metadata.
- File names: lowercase words with hyphens, describing the photo.
- Every `<img>` needs a meaningful `alt` text in the page's language.
- Gallery images from the original Webflow site live in `site/images/webflow/`.
- Background video: `site/videos/finland.mp4` (H.264, 1080p, no sound, about 5.6 MB).
  Replacements should be compressed the same way and stay under about 10 MB.

## Forms

The contact forms post to airform.io, which emails the message:

- `contact.html`, `fr/contact.html`, `ar/tsl-bn.html` → `sales@auroramajlis.com`
- `es/contacto.html` → `jani@auroramajlis.com`

Do not change form addresses or add other form services without the owners' approval.
Validation only allows forms that post to airform.io.

## Not allowed

- Loading scripts, styles, fonts, images or video from other servers (validation
  fails). Upload the file to `site/` instead.
- Tracking or analytics scripts without the owners' approval.
- Changes in `.github/`, `tools/` or `docs/` by the Majlis agent.
