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

import argparse
import json
import unittest
import uuid
from os import chdir
from os import makedirs
from os.path import dirname
from os.path import join
from shutil import rmtree
from tempfile import mkdtemp
from typing import List

from stown.__main__ import arg_parser
from stown.log import init_logging

DATADIR = "data"
TMPDIR = "tmp"
LJSON = "latest.json"
XJSON = "expected.json"


def load_json(path):
    with open(path, "rt") as f:
        return json.load(f)


def random_name(prefix="stown.", suffix="") -> str:
    return f"{prefix}{uuid.uuid4()}{suffix}"


def random_tmp(tmpdir=TMPDIR, suffix=".stown") -> str:
    return join(tmpdir, random_name(suffix=suffix))


class StownTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chdir(dirname(__file__))
        init_logging("DEBUG", "test.log")

    def setUp(self):
        rmtree(join(TMPDIR), ignore_errors=True)
        makedirs(join(TMPDIR, "healthy"))
        # Temporary directory outside of TMPDIR
        self.outside = mkdtemp(suffix=".stown")
        self.args = self.parse_args()

    def tearDown(self):
        rmtree(join(TMPDIR), ignore_errors=True)
        rmtree(self.outside, ignore_errors=True)

    def parse_args(self, flags: List[str] = []) -> argparse.Namespace:
        return arg_parser().parse_args(flags + [TMPDIR, DATADIR])

    def assert_json_equal(self, checkme: str, expected: str):
        c = load_json(checkme)
        x = load_json(expected)
        self.assertEqual(c, x)
