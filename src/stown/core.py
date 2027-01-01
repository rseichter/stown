"""
Copyright © 2025-2027 Ralph Seichter

This file is part of "stown".

stown is free software: you can redistribute it and/or modify it under the
terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version.

stown is distributed in the hope that it will be useful, but WITHOUT ANY
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with
stown. If not, see <https://www.gnu.org/licenses/>.
"""

from argparse import Namespace
from enum import Enum
from os import environ
from os import listdir
from os import readlink
from os import remove as os_remove
from os import stat
from os import symlink
from os.path import abspath
from os.path import commonpath
from os.path import dirname
from os.path import exists
from os.path import isdir
from os.path import islink
from os.path import join
from os.path import lexists
from os.path import realpath
from os.path import relpath
from re import search
from typing import List

from .log import log


class Status(Enum):
    OK = 0
    ERROR = 1  # unspecified error
    ACTION_UNKNOWN = 2
    CRUSH_DEPTH = 3
    FORBIDDEN = 4
    IDENTICAL = 5
    UNEXPECTED_PAIR = 6
    UNSUITABLE_TARGET = 7
    ESCAPING_LINK = 8

    def is_ok(self) -> bool:
        return self.value == Status.OK.value


class Permit(Enum):
    DENIED = 0
    FORCED = 1
    GRANTED = 2
    OVERRIDE = 3

    def is_denied(self) -> bool:
        return self.value == Permit.DENIED.value

    def is_forced(self) -> bool:
        return self.value == Permit.FORCED.value

    def is_granted(self) -> bool:
        return self.value == Permit.GRANTED.value


def fail(message: str, rc: Status = Status.ERROR) -> Status:
    log.error(message)
    return rc


def getenv(key, default=None):
    if key in environ:
        return environ[key]
    return default


def parsed_filename(fn: str, ignore_dot_prefix=False) -> str:
    if not ignore_dot_prefix and fn.startswith("dot-"):
        return f".{fn[4:]}"
    return fn


def remove(somepath, dry_run=True):
    if dry_run:
        suffix = " (dry)"
    else:
        suffix = ""
        os_remove(somepath)
    log.debug(f"removed {somepath}{suffix}")


def pathto(somepath, want_abspath: bool, relpath_start=None):
    if want_abspath:
        p = abspath(somepath)
    else:
        p = relpath(somepath, start=relpath_start)
    return p


def is_same_file(somepath, otherpath) -> bool:
    try:
        sp = stat(otherpath, follow_symlinks=False)
        op = stat(somepath, follow_symlinks=False)
        return sp.st_dev == op.st_dev and sp.st_ino == op.st_ino
    except FileNotFoundError:
        return False


def matches(regex, candidate: str) -> bool:
    if regex and search(regex, candidate):
        log.debug(f"{candidate} matches {regex}")
        return True
    log.debug(f"{candidate} does not match {regex}")
    return False


def is_ignored(args: Namespace, candidate: str) -> bool:
    return matches(args.ignore, candidate)


def is_contained(candidate: str, somedir: str) -> bool:
    # True if candidate is somedir or a subdirectory of somedir.
    try:
        return commonpath([candidate, somedir]) == somedir
    except ValueError:  # pragma: no cover
        # Different drives or a mix of absolute and relative paths.
        return False


def escapes_tree(target, root=None) -> bool:
    """
    Check whether target is a symlink leaving the target tree. This
    happens for absolute links, for relative links ascending past the
    root of the target tree, and for links that only stay inside the
    tree lexically while an intermediate symlink leads out of it. Both
    sides are fully resolved with realpath() so that traversal through a
    symlinked directory cannot slip past the check. Replacing such a link
    would discard a reference the user has intentionally placed outside
    of stown's reach, so these links are left alone unless explicitly
    overridden.
    """
    if not islink(target):
        return False
    try:
        dest = abspath(join(dirname(abspath(target)), readlink(target)))
    except OSError:  # pragma: no cover
        log.debug(f"Cannot resolve {target} -- assuming escaping link")
        return True
    # Links in nested directories are compared against the root of the
    # target tree, not against their own parent directory.
    if root is None:
        root = dirname(target)
    root = abspath(root)
    # realpath() resolves every symlink component. A dangling link still
    # yields a usable absolute path, so unresolved tails are preserved
    # rather than lost, which keeps the comparison meaningful.
    real_dest = realpath(dest)
    real_root = realpath(root)
    escapes = not is_contained(real_dest, real_root)
    log.debug(f"{target} resolves to {dest} (real {real_dest}, root {real_root}): escaping={escapes}")
    return escapes


def obtain_permit(args: Namespace, target, source) -> Permit:
    if is_same_file(target, source):
        per = Permit.DENIED
    elif not lexists(target):
        per = Permit.GRANTED
    elif matches(args.override, target):
        per = Permit.OVERRIDE
    elif args.force or args.action == "unlink":
        per = Permit.FORCED
    else:
        per = Permit.DENIED
    log.debug(f"write permit for {target}: {per}")
    return per


def linkto(args: Namespace, target, source, root=None) -> Status:
    """
    Link/unlink target to source. If target is already a symlink
    pointing to the correct source, it is a no-op.
    """
    # Normalize source against the parent directory of the target
    source = pathto(source, args.absolute, dirname(target))
    if is_same_file(target, source):
        return fail(f"Target {target} is identical to source", Status.IDENTICAL)
    if args.action == "link" and islink(target):
        # Idempotency check for link action
        try:
            if readlink(target) == source:
                log.debug(f"Link {target} -> {source} already exists")
                return Status.OK
        except OSError:  # pragma: no cover
            log.warn(f"Cannot read {target} -- possible broken link")
            pass
    permit = obtain_permit(args, target, source)
    if permit.is_denied():
        return fail(f"Target {target} denied", Status.FORBIDDEN)
    # Replacing an existing link that points outside the target tree is
    # not covered by --force, --override or the unlink action, since
    # these permits were meant for links under stown's control.
    if not permit.is_granted() and escapes_tree(target, root):
        return fail(f"Refusing to replace {target}: link escapes target tree", Status.ESCAPING_LINK)
    if not args.dry_run:
        if lexists(target):
            remove(target, args.dry_run)
        if args.action == "link":
            log.info(f"Link {target} -> {source}")
            symlink(source, target)
        elif args.action != "unlink":
            # Should only happen during unit tests, thanks to argparse.
            return fail(f"Unsupported action: {args.action}", Status.ACTION_UNKNOWN)
    return Status.OK


def is_suitable_target(somepath) -> bool:
    return (not exists(somepath)) or islink(somepath)


def stown(args: Namespace, target: str, sources: List[str], depth=0, parent_path=None, tree_root=None) -> Status:
    if depth >= args.depth:
        return fail(f"Depth limit ({depth}) reached", Status.CRUSH_DEPTH)
    # Root of the target tree, used to detect links escaping it. Nested
    # calls inherit it, since the target directory is not re-derived.
    if depth == 0:
        tree_root = dirname(abspath(target))
    for source in sources:
        if parent_path:
            source = join(parent_path, source)
        if not exists(source):
            log.warning(f"Skipping {source} (not found)")
            continue
        elif is_ignored(args, source):
            log.warning(f"Ignoring {source}")
            continue
        log.info(f"{'  '*depth}{target} -> {source}")
        if is_same_file(target, source):
            return fail(f"Source {source} and target are identical", Status.IDENTICAL)
        elif islink(target):
            rc = linkto(args, target, source, tree_root)
            if not rc.is_ok():
                return rc
        elif not lexists(target):
            return linkto(args, target, source, tree_root)
        elif isdir(source):
            for child in listdir(source):
                tchild = parsed_filename(child, args.no_dot)
                rc = stown(args, join(target, tchild), [child], depth + 1, source, tree_root)
                if not rc.is_ok():  # pragma: no cover
                    return rc
        elif not is_suitable_target(target):
            return fail(f"Unsuitable target {target}", Status.UNSUITABLE_TARGET)
        else:  # pragma: no cover
            return fail(f"Unexpected pair: target {target} and source {source}", Status.UNEXPECTED_PAIR)
    return Status.OK
