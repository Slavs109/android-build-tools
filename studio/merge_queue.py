#!/usr/bin/env python3
"""Merge agent branches one at a time into the current integration branch, testing each.

A branch that conflicts or fails the test command is rolled back and the next one is tried.
Nothing is pushed. main and master are never a target.
"""
import argparse
import os
import signal
import subprocess
import sys
from pathlib import Path

PROTECTED = {"main", "master"}


class Refused(Exception):
    pass


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise Refused(f"git {args[0]} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r


def target_branch(repo):
    """The checked-out branch, only if it is safe to merge into and reset."""
    name = git(repo, "symbolic-ref", "--quiet", "--short", "HEAD", check=False).stdout.strip()
    if not name:
        raise Refused("HEAD is detached: check out an integration branch")
    default = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD",
                  check=False).stdout.strip().removeprefix("origin/")
    if name.casefold() in PROTECTED or name == default:
        raise Refused(f"refusing to target {name}: main changes through a pull request")
    # Rollback uses reset --hard and clean, so there must be nothing of anyone's to lose.
    if git(repo, "status", "--porcelain", "--untracked-files=all").stdout.strip():
        raise Refused("worktree has uncommitted or untracked files")
    if git(repo, "rev-parse", "--quiet", "--verify", "MERGE_HEAD", check=False).returncode == 0:
        raise Refused("a merge is already in progress")
    return name


def run_test(repo, command, timeout):
    proc = subprocess.Popen(command, shell=True, cwd=repo, start_new_session=True)
    try:
        return proc.wait(timeout) == 0
    except subprocess.TimeoutExpired:
        return False
    finally:
        # Also stops anything the test left running, before the tree is reset.
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def restore(repo, target, commit):
    git(repo, "merge", "--abort", check=False)
    git(repo, "checkout", "--quiet", "--force", target)
    git(repo, "reset", "--quiet", "--hard", commit)
    git(repo, "clean", "--quiet", "-fd")


def merge_one(repo, target, branch, command, timeout):
    found = git(repo, "rev-parse", "--verify", "--quiet", "--end-of-options", branch + "^{commit}", check=False)
    if found.returncode:
        return "missing"
    sha, before = found.stdout.strip(), git(repo, "rev-parse", "HEAD").stdout.strip()
    if git(repo, "merge-base", "--is-ancestor", sha, before, check=False).returncode == 0:
        return "already merged"
    keep = before
    try:
        merged = git(repo, "merge", "--no-ff", "-m", f"Merge {branch} into {target}", sha, check=False)
        if merged.returncode:
            conflicts = git(repo, "diff", "--name-only", "--diff-filter=U").stdout.split()
            return f"conflict in {', '.join(conflicts)}" if conflicts else "merge failed"
        commit = git(repo, "rev-parse", "HEAD").stdout.strip()
        if not run_test(repo, command, timeout):
            return "tests failed"
        keep = commit
        return "merged"
    finally:
        restore(repo, target, keep)  # also after Ctrl-C; drops whatever the test wrote


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", type=Path, default=Path("."), help="worktree with the integration branch checked out")
    p.add_argument("--test", required=True, help="shell command; exit status 0 means keep the merge")
    p.add_argument("--timeout", type=float, default=1800, help="seconds per test run")
    p.add_argument("branches", nargs="+")
    a = p.parse_args(argv)
    failed = False
    try:
        target = target_branch(a.repo)
        for branch in a.branches:
            result = merge_one(a.repo, target, branch, a.test, a.timeout)
            failed |= result not in ("merged", "already merged")
            print(f"{branch}: {result}", flush=True)
    except Refused as e:
        print(e)
        return 2
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
