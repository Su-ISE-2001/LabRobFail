"""Stream a configuration test's output with a wall-clock limit."""

import os
import signal
import subprocess
import threading

TIMEOUT_SECONDS = 5 * 60


def run_with_logging(cmd, log_file, *, echo=False):
    """Return the exit code and merged output, or raise TimeoutExpired."""
    with subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=dict(os.environ, PYTHONUNBUFFERED="1"),
        start_new_session=os.name == "posix",
    ) as process:
        timed_out = False

        def expire():
            nonlocal timed_out
            # A descendant may still hold the pipe open after the parent exits.
            try:
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except ProcessLookupError:
                return
            timed_out = True

        # A timeout on wait() alone cannot interrupt a blocked readline().
        timer = threading.Timer(TIMEOUT_SECONDS, expire)
        timer.start()
        lines = []
        try:
            for line in process.stdout:
                log_file.write(line)
                log_file.flush()
                if echo:
                    print(line.rstrip())
                lines.append(line)
            return_code = process.wait()
        finally:
            timer.cancel()
            timer.join()

        if timed_out:
            raise subprocess.TimeoutExpired(cmd, TIMEOUT_SECONDS)
        return return_code, "".join(lines)
