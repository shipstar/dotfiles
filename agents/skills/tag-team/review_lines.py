#!/usr/bin/env python3
"""Make a GitHub review payload postable.

GitHub rejects the whole review (422) if any inline comment targets a line
outside the PR's diff hunks. This moves such comments into the review body
as permalinked bullets, and checks every body carries the 🤖 prefix.

Usage: review_lines.py BASE_SHA HEAD_SHA OWNER/REPO review.json
Rewrites review.json in place and prints a summary.
"""
import json
import re
import subprocess
import sys

ROBOT = "🤖"
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def commentable_lines(base, head):
    diff = subprocess.run(
        ["git", "diff", "-U3", "--no-color", "--no-ext-diff", base, head],
        check=True, capture_output=True, text=True,
    ).stdout
    lines = {}
    path = old_path = None
    old = new = 0
    for row in diff.splitlines():
        if row.startswith("--- "):
            old_path = None if row == "--- /dev/null" else row[6:]
            continue
        if row.startswith("+++ "):
            path = old_path if row == "+++ /dev/null" else row[6:]
            continue
        match = HUNK.match(row)
        if match:
            old, new = int(match.group(1)), int(match.group(2))
            continue
        if path is None or not row or row.startswith(("diff ", "index ", "\\")):
            continue
        sides = lines.setdefault(path, {"LEFT": set(), "RIGHT": set()})
        if row[0] == " ":
            sides["LEFT"].add(old)
            sides["RIGHT"].add(new)
            old += 1
            new += 1
        elif row[0] == "+":
            sides["RIGHT"].add(new)
            new += 1
        elif row[0] == "-":
            sides["LEFT"].add(old)
            old += 1
    return lines


def main():
    base, head, repo, payload_path = sys.argv[1:5]
    with open(payload_path, encoding="utf-8") as handle:
        review = json.load(handle)

    lines = commentable_lines(base, head)
    inline, moved = [], []
    for comment in review.get("comments", []):
        side = comment.get("side", "RIGHT")
        valid = lines.get(comment["path"], {}).get(side, set())
        wanted = [comment["line"]] + ([comment["start_line"]] if "start_line" in comment else [])
        if all(line in valid for line in wanted):
            inline.append(comment)
        else:
            moved.append(comment)

    body = review.get("body", "").rstrip()
    if moved:
        bullets = []
        for comment in moved:
            anchor = f"L{comment['start_line']}-L{comment['line']}" if "start_line" in comment else f"L{comment['line']}"
            sha = base if comment.get("side") == "LEFT" else head
            link = f"https://github.com/{repo}/blob/{sha}/{comment['path']}#{anchor}"
            text = comment["body"].strip()
            if text.startswith(ROBOT):
                text = text[len(ROBOT):].strip()
            bullets.append(f"- [`{comment['path']}:{anchor[1:]}`]({link}): {text}")
        section = "Outside the diff:\n\n" + "\n".join(bullets)
        body = f"{body}\n\n{section}" if body else f"{ROBOT} {section}"
    review["body"] = body
    review["comments"] = inline

    missing = [c["path"] for c in inline if not c["body"].lstrip().startswith(ROBOT)]
    if body and not body.lstrip().startswith(ROBOT):
        missing.append("(review body)")

    with open(payload_path, "w", encoding="utf-8") as handle:
        json.dump(review, handle, indent=2, ensure_ascii=False)

    print(f"inline: {len(inline)}  moved to body: {len(moved)}")
    for comment in moved:
        print(f"  moved {comment['path']}:{comment['line']} ({comment.get('side', 'RIGHT')})")
    if missing:
        print(f"MISSING {ROBOT} PREFIX: {', '.join(missing)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
