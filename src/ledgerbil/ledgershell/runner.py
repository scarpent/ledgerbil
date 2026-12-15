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
