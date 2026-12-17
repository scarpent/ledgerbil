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

import re
import sys

IN_FILE = "ledger-vars.YAML-tmLanguage"
OUT_FILE = "ledger.YAML-tmLanguage"


def do_the_things():
    out_file_data = ""
    variables = {}
    in_variables = False
    replacing = False
    with open(IN_FILE, "r") as file:
        for line in file:
            name, value = get_var_name_and_value(line)
            if replacing:
                out_file_data += get_text_with_replacements(line, variables)
            elif in_variables:
                out_file_data += line
                if (name, value) == ("end", "variables"):
                    replacing = True
                elif name and value:
                    # variables may contain other variables
                    variables[name] = get_text_with_replacements(value, variables)
            else:
                out_file_data += line
                if (name, value) == ("start", "variables"):
                    in_variables = True

    if not in_variables:
        raise RuntimeError("Start marker not found")
    elif not replacing:
        raise RuntimeError("End marker not found")

    write_yaml_tmlanguage_file(out_file_data)
    print(f"replaced {len(variables)} variables")


def write_yaml_tmlanguage_file(data):
    with open(OUT_FILE, "w") as file:
        file.write(data)


def get_text_with_replacements(text, variables):
    for placeholder, new_text in variables.items():
        text = text.replace("{{" + placeholder + "}}", new_text)
    return text


def get_var_name_and_value(line):
    m = re.match(r"^#\s*([^#\s]+)\s+(.*)$", line.strip())
    if m:
        name, value = m.groups()
        return name, value
    else:
        return None, None


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    do_the_things()


if __name__ == "__main__":
    sys.exit(main())  # pragma: no cover
