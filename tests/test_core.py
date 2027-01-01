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

import subprocess
import unittest
from os import makedirs
from os import readlink
from os import symlink
from os import unlink
from os.path import isabs
from os.path import islink
from os.path import join
from os.path import lexists
from shutil import move
from tempfile import gettempdir

from test_base import DATADIR
from test_base import LJSON
from test_base import TMPDIR
from test_base import XJSON
from test_base import StownTestCase
from test_base import random_name
from test_base import random_tmp

from stown.core import Status
from stown.core import getenv
from stown.core import linkto
from stown.core import obtain_permit
from stown.core import parsed_filename
from stown.core import pathto
from stown.core import remove
from stown.core import stown


class TestStown(StownTestCase):
    def test_getenv_default(self):
        """Check default value."""
        self.assertEqual(getenv(random_name(), XJSON), XJSON)

    def test_getenv_known_key(self):
        """Check known-to-exist key."""
        self.assertIsNotNone(getenv("LANG"))

    def test_permit_denied(self):
        """Ensure permission is withheld."""
        p = obtain_permit(self.args, ".", DATADIR)
        self.assertTrue(p.is_denied())

    def test_permit_forced(self):
        rnd = random_tmp()
        with open(rnd, "wt") as f:
            print(file=f)
        a = self.parse_args(["--force"])
        p = obtain_permit(a, rnd, XJSON)
        """Ensure permission is force-granted."""
        self.assertTrue(p.is_forced())

    def test_permit_granted(self):
        """Ensure permission is granted for a non-existing name."""
        p = obtain_permit(self.args, random_name(), XJSON)
        self.assertTrue(p.is_granted())

    def test_permit_identical_files(self):
        """No permission for identical files."""
        p = obtain_permit(self.args, XJSON, XJSON)
        self.assertTrue(p.is_denied())

    def test_linkto_forbidden(self):
        """Check status: forbidden."""
        self.assertEqual(linkto(self.args, ".", DATADIR), Status.FORBIDDEN)

    def test_linkto_identical(self):
        """Check status: identical."""
        self.assertEqual(linkto(self.args, XJSON, XJSON), Status.IDENTICAL)

    def test_linkto_idempotent(self):
        """Check matching status for idempotent op."""
        rnd = random_name()
        self.assertEqual(linkto(self.args, rnd, XJSON), Status.OK)
        self.assertEqual(linkto(self.args, rnd, XJSON), Status.OK)
        unlink(rnd)

    def test_linkto_unsupported_action(self):
        """Check status: requested action is unknown."""
        a = self.parse_args(["-f"])
        a.action = "smile"
        t = random_tmp()
        symlink(XJSON, t)
        self.assertEqual(linkto(a, t, XJSON), Status.ACTION_UNKNOWN)

    def test_linkto_existing_force(self):
        """Ensure that forced link creation succeeds."""
        rnd = random_tmp()
        with open(rnd, "wt") as f:
            print(file=f)
        a = self.parse_args(["--force"])
        ln = linkto(a, rnd, XJSON)
        self.assertTrue(ln.is_ok())

    def test_unlink_nonexistent(self):
        """Unlinking of non-existent symlink is a no-op."""
        a = self.parse_args(["--action", "unlink"])
        ln = linkto(a, random_name(), XJSON)
        self.assertTrue(ln.is_ok())

    def test_linkto_existing_force_dry(self):
        """Anything goes with the combination of --dry and --force."""
        a = self.parse_args(["-d", "-f"])
        ln = linkto(a, ".", XJSON)
        self.assertTrue(ln.is_ok())

    def test_linkto_escape_via_symlinked_dir(self):
        """Force must not modify a link that traverses out of the tree."""
        a = self.parse_args(["--force"])
        makedirs(join(self.outside, "foo"))
        symlink(self.outside, join(TMPDIR, "bar"))
        t = random_tmp()
        # Points at 'foo' reachable only through the symlink.
        symlink("bar/foo", t)
        self.assertEqual(linkto(a, t, DATADIR, TMPDIR), Status.ESCAPING_LINK)
        self.assertTrue(islink(t))
        self.assertEqual(readlink(t), "bar/foo", msg="must not be modified")

    def test_linkto_escape_force(self):
        """Force does not apply to links escaping the target tree."""
        a = self.parse_args(["--force"])
        t = random_tmp()
        symlink(f"../{XJSON}", t)
        self.assertEqual(linkto(a, t, DATADIR, TMPDIR), Status.ESCAPING_LINK)
        self.assertTrue(islink(t))

    def test_stown_escape_force(self):
        """Equivalent test through stown(), not just linkto().

        Checks what test_linkto_escape_force() does, but through
        a different path.
        """
        a = self.parse_args(["--force"])
        t = random_tmp()
        symlink(f"../{XJSON}", t)
        self.assertEqual(stown(a, t, [DATADIR]), Status.ESCAPING_LINK)
        self.assertTrue(islink(t))

    def test_linkto_escape_unlink(self):
        """Unlink action must not remove escaping links."""
        a = self.parse_args(["--action", "unlink"])
        t = random_tmp()
        symlink(f"../{XJSON}", t)
        self.assertEqual(linkto(a, t, DATADIR, TMPDIR), Status.ESCAPING_LINK)
        self.assertTrue(islink(t))

    def test_linkto_escape_new(self):
        """A new target is not considered an escaping link."""
        self.assertTrue(linkto(self.args, random_tmp(), DATADIR, TMPDIR).is_ok())

    def test_maxdepth(self):
        a = self.parse_args(["--depth", "0"])
        self.assertEqual(stown(a, "x", ["y"]), Status.CRUSH_DEPTH)

    def test_stown_unexpected(self):
        b = random_tmp()
        with open(b, "wt") as f:
            print(file=f)
        c = random_tmp()
        with open(c, "wt") as f:
            print(file=f)
        self.assertEqual(stown(self.args, b, [c]), Status.UNSUITABLE_TARGET)

    def test_stown_link(self):
        a = self.args
        b = random_tmp()
        c = join(DATADIR, "salt")
        symlink(c, b)
        self.assertEqual(stown(a, b, [c]), Status.FORBIDDEN)

    def test_linkto_new(self):
        ln = linkto(self.args, random_tmp(), XJSON)
        self.assertTrue(ln.is_ok())

    def test_linkto_new_dry(self):
        a = self.parse_args(["-d"])
        ln = linkto(a, random_tmp(), XJSON)
        self.assertTrue(ln.is_ok())

    def test_parsed_fn(self):
        n = random_name(prefix="")
        self.assertEqual(parsed_filename(f"dot-{n}"), f".{n}")

    def test_parsed_fn_ignore_dot(self):
        n = random_name(prefix="dot-")
        self.assertEqual(parsed_filename(n, ignore_dot_prefix=True), n)

    def test_parsed_fn_nodot(self):
        n = random_name(prefix="nodot-")
        self.assertEqual(parsed_filename(n), n)

    def test_pathto(self):
        ap = pathto(XJSON, want_abspath=True)
        self.assertTrue(isabs(ap))

    def test_same_file(self):
        st = stown(self.args, ".", ["."])
        self.assertEqual(st, Status.IDENTICAL)

    def test_remove_dry(self):
        remove("/any/path", dry_run=True)

    def test_remove_missing(self):
        with self.assertRaises(FileNotFoundError):
            remove("/missing/path", dry_run=False)

    def test_stown(self):
        st = stown(self.args, self.args.target, self.args.source)
        self.assertTrue(st.is_ok())
        tmp = random_tmp(gettempdir(), suffix=".json")
        subprocess.run(["tree", "-aJ", "-o", tmp, self.args.target])
        self.maxDiff = None
        move(tmp, LJSON)
        self.assert_json_equal(LJSON, XJSON)

    def test_missing_source(self):
        st = stown(self.args, self.args.target, [random_name()])
        self.assertTrue(st.is_ok())

    def test_unlink_random(self):
        a = self.parse_args(["-a", "unlink"])
        t = random_tmp()
        symlink(XJSON, t)
        st = stown(a, t, [XJSON])
        self.assertTrue(st.is_ok())
        self.assertFalse(lexists(t))

    def test_override_target(self):
        a = self.parse_args(["--override", r"\.(py|tmp)$"])
        t = random_tmp(suffix=".tmp")
        symlink(XJSON, t)
        st = stown(a, t, [XJSON])
        self.assertTrue(st.is_ok())

    def test_ignore_source(self):
        a = self.parse_args(["--ignore", r"\.json$"])
        t = random_tmp()
        st = stown(a, t, [XJSON])
        self.assertTrue(st.is_ok())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
