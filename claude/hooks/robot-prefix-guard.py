#!/usr/bin/env python3
"""PreToolUse hook (Bash matcher): GitHub comments and reviews an agent posts
on Kyle's behalf must start with 🤖.

Covers `gh pr comment`, `gh issue comment`, `gh pr review`, and `gh api`
writes to comment/review/reply endpoints (REST and GraphQL mutations). Text
is checked wherever it lives: inline flags, heredoc substitutions,
`--body-file`, `-F body=@file`, and `--input` JSON (including a review's
`comments[].body`). Bodies piped through stdin can't be inspected, so those
are denied with instructions to use a file.
"""
import json
import os
import re
import shlex
import sys

ROBOT = "🤖"
HEREDOC_WRAPPER = re.compile(r"""^\$\(\s*cat\s*<<-?\s*['"]?(\w+)['"]?[^\n]*\n(.*?)\n\s*\1\s*\)\s*$""", re.S)
COMMENT_ENDPOINT = re.compile(r"(^|/)(comments|reviews|replies)(/|$|\?)|/reviews/\d+/events")
GRAPHQL_COMMENT_MUTATION = re.compile(
    r"\b(addComment|addPullRequestReview|addPullRequestReviewComment|addPullRequestReviewThread"
    r"|addPullRequestReviewThreadReply|submitPullRequestReview|updateIssueComment"
    r"|updatePullRequestReviewComment|updatePullRequestReview)\b"
)
BODY_KEY = re.compile(r"(^|\])\[?body\]?$|^body$")


def deny(reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(0)


def unwrap(value):
    match = HEREDOC_WRAPPER.match(value.strip())
    return match.group(2) if match else value


def read_file(path):
    if path == "-":
        deny(f"Blocked: GitHub comment text piped via stdin can't be checked for the {ROBOT} prefix. "
             "Write the body to a file and pass it with --body-file / -F body=@file / --input file.")
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return None


def bodies_in_json(text):
    try:
        payload = json.loads(text)
    except ValueError:
        return None
    found = []
    if isinstance(payload, dict):
        if isinstance(payload.get("body"), str):
            found.append(payload["body"])
        for comment in payload.get("comments") or []:
            if isinstance(comment, dict) and isinstance(comment.get("body"), str):
                found.append(comment["body"])
        variables = payload.get("variables")
        if isinstance(variables, dict):
            found.extend(v for k, v in variables.items() if BODY_KEY.search(k) and isinstance(v, str))
        query = payload.get("query")
        if isinstance(query, str):
            found.extend(re.findall(r'\bbody:\s*"((?:[^"\\]|\\.)*)"', query))
    return found


def value_after(tokens, i):
    token = tokens[i]
    if "=" in token and token.startswith("--"):
        return token.split("=", 1)[1], i
    if i + 1 < len(tokens):
        return tokens[i + 1], i + 1
    return None, i


def split_segments(tokens):
    segment = []
    for token in tokens:
        if token in ("&&", "||", ";", "|", "&"):
            if segment:
                yield segment
            segment = []
        else:
            segment.append(token)
    if segment:
        yield segment


def gh_subcommand_bodies(args):
    """args: tokens after `gh pr|issue comment|review`."""
    bodies = []
    i = 0
    while i < len(args):
        token = args[i]
        if token in ("-b", "--body") or token.startswith("--body="):
            value, i = value_after(args, i)
            if value is not None:
                bodies.append(unwrap(value))
        elif token in ("-F", "--body-file") or token.startswith("--body-file="):
            value, i = value_after(args, i)
            if value is not None:
                content = read_file(value)
                if content is not None:
                    bodies.append(content)
        i += 1
    return bodies


def gh_api_bodies(args):
    endpoint = next((a for a in args if not a.startswith("-") and ("/" in a or a == "graphql")), None)
    if endpoint is None:
        return []
    method = None
    fields = []
    input_file = None
    i = 0
    while i < len(args):
        token = args[i]
        if token in ("-X", "--method") or token.startswith("--method="):
            method, i = value_after(args, i)
        elif token in ("-f", "-F", "--field", "--raw-field") or token.startswith(("--field=", "--raw-field=")):
            value, i = value_after(args, i)
            if value is not None and "=" in value:
                key, raw = value.split("=", 1)
                typed = token in ("-F", "--field") or token.startswith("--field=")
                fields.append((key, raw, typed))
        elif token == "--input" or token.startswith("--input="):
            input_file, i = value_after(args, i)
        i += 1

    if method and method.upper() in ("GET", "DELETE", "HEAD"):
        return []
    if not method and not fields and input_file is None:
        return []

    is_graphql = endpoint == "graphql"
    if is_graphql:
        query_text = " ".join(raw for key, raw, _ in fields if key == "query")
        if input_file:
            query_text += read_file(input_file) or ""
        if not GRAPHQL_COMMENT_MUTATION.search(query_text):
            return []
    elif not COMMENT_ENDPOINT.search(endpoint) or endpoint.rstrip("/").endswith("/dismissals"):
        return []

    bodies = []
    for key, raw, typed in fields:
        if key == "query":
            bodies.extend(re.findall(r'\bbody:\s*"((?:[^"\\]|\\.)*)"', raw))
        elif BODY_KEY.search(key):
            if typed and raw.startswith("@"):
                content = read_file(raw[1:])
                if content is not None:
                    bodies.append(content)
            else:
                bodies.append(unwrap(raw))
    if input_file is not None:
        content = read_file(input_file)
        if content is not None:
            bodies.extend(bodies_in_json(content) or [])
    return bodies


def bodies_in_command(cmd):
    try:
        lexer = shlex.shlex(cmd, posix=True, punctuation_chars="|&;")
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return None
    bodies = []
    for segment in split_segments(tokens):
        if "gh" not in segment:
            continue
        args = segment[segment.index("gh") + 1:]
        if args[:2] in (["pr", "comment"], ["issue", "comment"], ["pr", "review"]):
            bodies.extend(gh_subcommand_bodies(args[2:]))
        elif args[:1] == ["api"]:
            bodies.extend(gh_api_bodies(args[1:]))
    return bodies


def fallback_violation(cmd):
    """shlex couldn't parse the command: look for inline body values that don't lead with the robot."""
    for match in re.finditer(r"""(--body[= ]|-b |(?:-f|-F|--field|--raw-field) \S*body\]?=)\s*(['"]?)""", cmd):
        rest = cmd[match.end():]
        heredoc = re.match(r"""\$\(\s*cat\s*<<-?\s*['"]?\w+['"]?[^\n]*\n""", rest)
        if heredoc:
            rest = rest[heredoc.end():]
        if rest.startswith("@"):
            continue
        if not rest.lstrip().startswith(ROBOT):
            return True
    return False


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    command = (data.get("tool_input") or {}).get("command")
    if isinstance(command, list):
        command = shlex.join(command)
    if not command or not re.search(r"(^|[^\w-])gh\s+(pr|issue|api)\b", command):
        return

    bodies = bodies_in_command(command)
    if bodies is None:
        violation = bool(re.search(r"gh\s+(pr\s+(comment|review)|issue\s+comment|api\b)", command)) and fallback_violation(command)
    else:
        violation = any(body.strip() and not body.lstrip().startswith(ROBOT) for body in bodies)

    if violation:
        deny(f"Blocked: every GitHub comment, review body, and review line comment an agent posts on Kyle's "
             f"behalf must start with {ROBOT} (e.g. \"{ROBOT} Should this be memoized?\"). Add the prefix to each "
             "body — including every entry in a review's comments[] — and retry.")


if __name__ == "__main__":
    main()
