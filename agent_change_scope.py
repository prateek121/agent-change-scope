"""Check staged or committed Git paths against the directories assigned to a coding agent."""
import argparse
import json
import subprocess
import sys


def check_paths(data, roots):
    if data and not data.endswith(b"\0"):
        raise ValueError("Incomplete Git path list")
    paths = data[:-1].decode("utf-8").split("\0") if data else []
    for path in [*roots, *paths]:
        if "\\" in path or any(part in ("", ".", "..") for part in path.split("/")):
            raise ValueError("Use repository-relative paths with no trailing slash")
    prefixes = tuple(root + "/" for root in roots)
    outside = [path for path in paths if not path.startswith(prefixes)]
    return {"checked": len(paths), "outside_scope": outside}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow", action="append", required=True, help="Allowed directory, repeatable")
    parser.add_argument("--base", help="Full base commit ID to compare with HEAD instead of checking staged files")
    parser.add_argument("--summary", action="store_true", help="Print counts without filenames")
    parser.add_argument("--require-changes", action="store_true", help="Return 1 if no paths were checked")
    args = parser.parse_args()
    revisions = ["--cached"]
    if args.base:
        if len(args.base) not in (40, 64) or any(c not in "0123456789abcdefABCDEF" for c in args.base):
            parser.error("Expected a full base commit ID")
        revisions = [args.base, "HEAD"]
    try:
        command = ["git", "-c", "diff.relative=false", "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                   "--ignore-submodules=none", "--name-only", "-z", *revisions, "--"]
        data = subprocess.check_output(command, timeout=60)
        result = check_paths(data, args.allow)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    outside = len(result["outside_scope"])
    if args.summary:
        result = {"checked": result["checked"], "outside_scope_count": outside}
    print(json.dumps(result, indent=2))
    return int(outside > 0 or (args.require_changes and result["checked"] == 0))


if __name__ == "__main__":
    sys.exit(main())
