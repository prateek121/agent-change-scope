# Agent Change Scope

Check whether a coding agent changed files outside the directories assigned to a task. The check reads a local Git diff and returns JSON.

## Install

Install from [PyPI](https://pypi.org/project/agent-change-scope/) in a Python 3.9+ virtual environment with Git available.

```sh
python3 -m pip install agent-change-scope
agent-change-scope --help
```

## Try an out-of-scope change

This example runs in a temporary Git repository. The second file is in a sibling directory, so the check exits 1.

```sh
(
  set -e
  cd "$(mktemp -d)"
  git init -q
  mkdir src src-old
  touch src/allowed.txt src-old/review.txt
  git add -- src src-old
  agent-change-scope --allow src
)
```

Expected JSON is `{"checked": 2, "outside_scope": ["src-old/review.txt"]}`. For a private checkout, use `--summary` to print only `checked` and `outside_scope_count`. Use `--require-changes` to flag an empty comparison, for example when CI accidentally selects HEAD as both revisions.

## Check a staged change

From the project checkout, stage the proposed changes and run the check with your allowed directories.

```sh
agent-change-scope --allow src --allow tests
```

A move from `deploy/config` to `src/config` reports the deletion outside the allowed directories. Git supplies NUL-delimited paths with rename detection off, so spaces and newlines survive. Use `--base FULL_COMMIT_ID` to compare a trusted commit with HEAD. Paths are repository-relative, case sensitive, and matched at directory boundaries.

Checks cover the entire checkout even when run from a subdirectory with Git’s `diff.relative` setting enabled. The override applies only to the check.

## GitHub Actions

Use a trusted workflow and reviewer-controlled directory list. This example checks the proposed merge result against the base commit.

```yaml
on: pull_request
permissions:
  contents: read
jobs:
  scope:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: prateek121/agent-change-scope@v1.1.0
        with:
          base: ${{ github.event.pull_request.base.sha }}
          summary: "true"
          require_changes: "true"
          allow: |
            src
            tests
```

Keep the workflow trigger unfiltered. A `paths` or `paths-ignore` filter can skip the entire check on a large pull request. [GitHub.com documents a 3,000-file limit for path filters](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#git-diff-comparisons). The example above lets the job start and uses local Git to review the full diff.

This checks tracked paths, including deletions. Review file contents, symlinks, submodule changes, unstaged and untracked files separately. A path check cannot confine a process or establish that code is safe to run.

## Exit codes

Exit 0 means all checked paths are allowed. Exit 1 means at least one path is outside scope or a required comparison was empty. Exit 2 means an input or Git error. Both Action options default to false. Run `python3 -m unittest discover -v` from the [source checkout](https://github.com/prateek121/agent-change-scope). MIT licensed.
