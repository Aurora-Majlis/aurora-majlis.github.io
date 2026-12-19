"""Check the website in site/ before it is published.

Fails (exit code 1) when:
  - a page or stylesheet points to a local file that does not exist,
  - a page loads a script, stylesheet, image, video or font from another server
    (links to other sites are fine; only files the page itself loads count),
  - a contact form sends to a service that is not on the allowlist,
  - an HTML page has unbalanced tags (a sign of a broken edit),
  - a new image is not WebP/SVG, is too large, too wide, or still has metadata
    (EXIF/GPS/XMP). Only checked with --changed-since, for files added since then.

Usage:
    python tools/validate_site.py                       # whole site
    python tools/validate_site.py --changed-since main  # also check new images
"""
import argparse
import html.parser
import os
import re
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")

FORM_HOSTS = {"airform.io"}
MAX_IMAGE_BYTES = 1_500_000
MAX_IMAGE_WIDTH = 2000
NEW_IMAGE_TYPES = {".webp", ".svg"}

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}
# Elements the HTML spec lets authors leave open; never counted as errors.
OPTIONAL_CLOSE = {"p", "li", "dt", "dd", "option", "tr", "td", "th", "thead", "tbody", "tfoot"}


class PageParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.tag_errors = [], []
        self.loads, self.local, self.forms = [], [], []
        self.in_json = False
        self.json_text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))
        if tag == "script" and "w-json" in (a.get("class") or ""):
            self.in_json = True
        # Files the page loads itself.
        load_attrs = {"script": ["src"], "img": ["src"], "source": ["src"], "video": ["src", "poster"],
                      "audio": ["src"], "iframe": ["src"], "embed": ["src"], "track": ["src"]}
        for attr in load_attrs.get(tag, []):
            if a.get(attr):
                self.loads.append(a[attr])
        if tag == "link" and a.get("href"):
            rel = (a.get("rel") or "").lower()
            if any(r in rel for r in ("stylesheet", "icon", "preload", "manifest")):
                self.loads.append(a["href"])
            elif "preconnect" in rel or "dns-prefetch" in rel:
                self.loads.append(a["href"])
        for attr in ("srcset",):
            if a.get(attr):
                self.loads += [p.strip().split(" ")[0] for p in a[attr].split(",") if p.strip()]
        if a.get("style"):
            self.loads += re.findall(r"url\(\s*['\"]?([^'\")]+)", a["style"])
        if tag == "a" and a.get("href"):
            self.local.append(a["href"])
        if tag == "form" and a.get("action"):
            self.forms.append(a["action"])

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for open_tag, line in self.stack[i + 1:]:
                    if open_tag not in OPTIONAL_CLOSE:
                        self.tag_errors.append(f"<{open_tag}> on line {line} is never closed")
                del self.stack[i:]
                return
        self.tag_errors.append(f"</{tag}> on line {self.getpos()[0]} has no matching <{tag}>")

    def handle_data(self, data):
        if self.in_json:
            self.json_text.append(data)


def is_external(ref):
    return bool(re.match(r"^(https?:)?//", ref))


def local_target(page_path, ref):
    ref = ref.split("#")[0].split("?")[0]
    if not ref or re.match(r"^(mailto:|tel:|javascript:|data:|sms:)", ref) or is_external(ref):
        return None
    base = SITE if ref.startswith("/") else os.path.dirname(page_path)
    return os.path.normpath(os.path.join(base, urllib.parse.unquote(ref.lstrip("/"))))


def exists(target):
    return (os.path.isfile(target) or os.path.isfile(target + ".html")
            or os.path.isfile(os.path.join(target, "index.html")))


def check_pages(errors):
    for d, _, files in os.walk(SITE):
        for f in files:
            path = os.path.join(d, f)
            rel = os.path.relpath(path, SITE).replace(os.sep, "/")
            if f.endswith(".css"):
                css = open(path, encoding="utf-8", errors="replace").read()
                for ref in re.findall(r"url\(\s*['\"]?([^'\")]+)", css):
                    if is_external(ref):
                        errors.append(f"{rel}: loads a file from another server: {ref}")
                    else:
                        t = local_target(path, ref)
                        if t and not exists(t):
                            errors.append(f"{rel}: missing file {ref}")
                continue
            if not f.endswith(".html"):
                continue
            text = open(path, encoding="utf-8", errors="replace").read()
            p = PageParser()
            p.feed(text)
            p.close()
            for open_tag, line in p.stack:
                if open_tag not in OPTIONAL_CLOSE | {"html", "body", "head"}:
                    p.tag_errors.append(f"<{open_tag}> on line {line} is never closed")
            errors += [f"{rel}: {e}" for e in p.tag_errors]
            json_urls = re.findall(r'"url"\s*:\s*"([^"]+)"', "".join(p.json_text))
            for ref in p.loads + json_urls:
                if is_external(ref):
                    errors.append(f"{rel}: loads a file from another server: {ref}")
                else:
                    t = local_target(path, ref)
                    if t and not exists(t):
                        errors.append(f"{rel}: missing file {ref}")
            for ref in p.local:
                t = local_target(path, ref)
                if t and not exists(t):
                    errors.append(f"{rel}: link to a page or file that does not exist: {ref}")
            for action in p.forms:
                host = urllib.parse.urlparse(action).netloc
                if is_external(action) and host not in FORM_HOSTS:
                    errors.append(f"{rel}: form sends to a service that is not allowed: {action}")


def added_files(base):
    out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=A", f"{base}...HEAD", "--", "site/"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]


def check_new_images(base, errors):
    from PIL import Image  # only needed here

    for rel in added_files(base):
        path = os.path.join(ROOT, rel)
        ext = os.path.splitext(rel)[1].lower()
        if not rel.startswith("site/images/"):
            if ext in {".jpg", ".jpeg", ".png", ".gif", ".heic", ".webp", ".avif", ".tif", ".tiff"}:
                errors.append(f"{rel}: images belong in site/images/")
            continue
        if ext not in NEW_IMAGE_TYPES:
            errors.append(f"{rel}: new images must be WebP (convert with tools/process_images.py)")
            continue
        size = os.path.getsize(path)
        if size > MAX_IMAGE_BYTES:
            errors.append(f"{rel}: {size // 1000} kB is too large (max {MAX_IMAGE_BYTES // 1000} kB)")
        if ext == ".svg":
            continue
        with Image.open(path) as im:
            if im.width > MAX_IMAGE_WIDTH:
                errors.append(f"{rel}: {im.width} px wide (max {MAX_IMAGE_WIDTH})")
            if len(im.getexif()) or im.info.get("exif") or im.info.get("xmp"):
                errors.append(f"{rel}: still contains metadata (EXIF/GPS/XMP)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--changed-since", help="git ref to compare with, e.g. origin/main")
    args = ap.parse_args()

    errors = []
    check_pages(errors)
    if args.changed_since:
        check_new_images(args.changed_since, errors)

    if errors:
        print(f"Found {len(errors)} problem(s):")
        for e in errors:
            print("  - " + e)
        sys.exit(1)
    print("Site OK: all files present, nothing loaded from other servers.")


if __name__ == "__main__":
    main()
