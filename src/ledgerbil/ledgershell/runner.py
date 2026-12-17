# Copyright (C) 2013-2026 Scott Carpenter
#
# This file is part of ledgerbil.
#
# ledgerbil is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the
# Free Software Foundation, either version 3 of the License, or (at your
# option) any later version.
#
# ledgerbil is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with ledgerbil. If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import subprocess

from ..settings_getter import require_setting


def get_ledger_command(args=None):
    files = []
    for f in require_setting("LEDGER_FILES"):
        files += ["-f", os.path.join(require_setting("LEDGER_DIR"), f)]
    return require_setting("LEDGER_COMMAND") + tuple(files) + (args or ())


def get_ledger_output(args=None):
    cmd = get_ledger_command(args)
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    output, _ = process.communicate()
    if process.returncode:
        # ledger's own error message has already gone to stderr
        raise SystemExit(f"ledgerbil: ledger failed (exit status {process.returncode})")
    return output.decode("utf-8").rstrip()
