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

import unittest
from os import makedirs
from os import mkdir
from os import symlink
from os.path import abspath
from os.path import join
from os.path import realpath

from test_base import DATADIR
from test_base import TMPDIR
from test_base import XJSON
from test_base import StownTestCase
from test_base import random_tmp

from stown.core import escapes_tree


class TestEscape(StownTestCase):
    def test_escapes_abs(self):
        """An absolute link pointing outside the target tree."""
        t = random_tmp()
        symlink(abspath(XJSON), t)
        self.assertTrue(escapes_tree(t, TMPDIR))

    def test_escapes_rel(self):
        """A relative link ascending past the target tree."""
        t = random_tmp()
        symlink(f"../{XJSON}", t)
        self.assertTrue(escapes_tree(t, TMPDIR))

    def test_escapes_inside(self):
        """A link pointing elsewhere inside the target tree."""
        p = join(TMPDIR, "healthy", "foo")
        symlink(DATADIR, p)
        self.assertFalse(escapes_tree(p, TMPDIR))

    def test_escapes_nested(self):
        """A nested link stays valid even though it climbs one level."""
        p = join(TMPDIR, "healthy", "bar")
        symlink("../healthy", p)
        self.assertFalse(escapes_tree(p, TMPDIR))

    def test_escapes_regfile(self):
        """Regular files are never reported as escaping links."""
        t = random_tmp()
        with open(t, "wt") as f:
            print(t, file=f)
        self.assertFalse(escapes_tree(t, TMPDIR))

    def test_escapes_dangling(self):
        """A dangling relative link still stays within the tree."""
        t = random_tmp()
        symlink("./dangling", t)
        self.assertFalse(escapes_tree(t, TMPDIR))

    def test_escapes_symdir(self):
        """A link inside the tree that traverses a symlink leading out of it.

        The link target sits lexically inside TMPDIR, so a purely lexical
        containment check accepts it. Resolving the path exposes that an
        intermediate symlink leaves the tree, which must be reported.
        """
        # Reach a real directory outside the tree through a symlink that
        # lives inside it.
        makedirs(join(self.outside, "payload"), exist_ok=True)
        symlink(self.outside, join(TMPDIR, "out"))
        t = random_tmp()
        symlink("out/payload", t)
        root = realpath(TMPDIR)
        # Guard the premise of the test: lexical inside, resolved outside.
        self.assertFalse(realpath(t).startswith(root))
        self.assertTrue(escapes_tree(t, TMPDIR))

    def test_escapes_prefix(self):
        """A sibling directory must not be confused for a subdirectory.

        Guards against a startswith() containment test matching "/tmp/x"
        against "/tmp/x-evil".
        """
        sibling = join(self.outside, "sibling")
        makedirs(sibling, exist_ok=True)
        t = random_tmp()
        symlink(sibling, t)
        self.assertTrue(escapes_tree(t, TMPDIR))

    def test_escapes_sibling(self):
        """Component-wise containment keeps a genuine child accepted."""
        mkdir(join(TMPDIR, "nested"))
        t = random_tmp()
        symlink("nested", t)
        self.assertFalse(escapes_tree(t, TMPDIR))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
