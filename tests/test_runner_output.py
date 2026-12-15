import io
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from runner_output import run_with_logging


class RunnerOutputTests(unittest.TestCase):
    def test_preserves_output_and_exit_code(self):
        log = io.StringIO()
        cmd = [sys.executable, "-c", "import sys; print('done', file=sys.stderr); sys.exit(3)"]
        self.assertEqual(run_with_logging(cmd, log), (3, "done\n"))
        self.assertEqual(log.getvalue(), "done\n")

    @patch("runner_output.TIMEOUT_SECONDS", 0.5)
    def test_timeout_without_a_complete_line(self):
        for prefix in ("", "print('partial', end='', flush=True); "):
            with self.subTest(prefix=prefix):
                log = io.StringIO()
                cmd = [sys.executable, "-c", prefix + "import time; time.sleep(3)"]
                with self.assertRaises(subprocess.TimeoutExpired):
                    run_with_logging(cmd, log)
                self.assertEqual(log.getvalue(), "partial" if prefix else "")

    @unittest.skipUnless(os.name == "posix", "requires POSIX process groups")
    @patch("runner_output.TIMEOUT_SECONDS", 0.5)
    def test_descendant_holding_pipe_open(self):
        script = (
            "import subprocess, sys; "
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(3)'])"
        )
        with self.assertRaises(subprocess.TimeoutExpired):
            run_with_logging([sys.executable, "-c", script], io.StringIO())
