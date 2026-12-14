"""Unit Test Helpers

Redirector: Capture streams (older tests; new tests use capsys)
"""

import sys
from io import StringIO
from unittest import TestCase


class Redirector(TestCase):
    def setUp(self):
        self.savestdout = sys.stdout
        self.reset_redirect()

        self.savestderr = sys.stderr
        self.reset_err_redirect()

    def tearDown(self):
        self.redirect.close()
        sys.stdout = self.savestdout

        self.redirecterr.close()
        sys.stderr = self.savestderr

    def reset_redirect(self):
        self.redirect = StringIO()
        sys.stdout = self.redirect

    def reset_err_redirect(self):
        self.redirecterr = StringIO()
        sys.stderr = self.redirecterr
