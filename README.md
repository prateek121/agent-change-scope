# Agent Change Scope

Check whether a coding agent stayed inside the directories assigned to a task. Run from a Git checkout after staging the proposed changes.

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
      - uses: prateek121/agent-change-scope@v1.0.1
        with:
          base: ${{ github.event.pull_request.base.sha }}
          allow: |
            src
            tests
```

Keep the workflow trigger unfiltered. A `paths` or `paths-ignore` filter can skip the entire check on a large pull request. [GitHub.com documents a 3,000-file limit for path filters](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#git-diff-comparisons). The example above lets the job start and uses local Git to review the full diff.

This checks tracked paths, including deletions. Review file contents, symlinks, submodule changes, unstaged and untracked files separately. A path check cannot confine a process or establish that code is safe to run.

## Install and test

In a Python 3.9+ virtual environment with Git available, run the following command.

```sh
python3 -m pip install "git+https://github.com/prateek121/agent-change-scope.git@v1.0.1"
```

Exit codes are 0 for clean, 1 for review findings and 2 for invalid input or command errors. Run `python3 -m unittest discover -v` in the checkout. MIT licensed.
