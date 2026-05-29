"""
runner.py — Core CommandRunner class for cmdrun.
"""

import subprocess
import os
import sys
import json
from datetime import datetime
from typing import Optional, Union

# ------------------------------------------------------------------ #
#  Optional color support via colorama                                #
# ------------------------------------------------------------------ #

try:
    from colorama import Fore, Style, init as _colorama_init
    _colorama_init(autoreset=True)
    _HAS_COLOR = True
except ImportError:
    _HAS_COLOR = False


def _c(text: str, color_code: str) -> str:
    """Apply color if colorama is available."""
    if _HAS_COLOR:
        return color_code + text + Style.RESET_ALL
    return text


class CommandRunner:
    """
    Runs shell commands in a persistent working directory, keeping a full
    log of every command, its output, and its exit code.

    Example::

        from cmdrun import cmd

        cmd.cd("/tmp")
        cmd.run("echo Hello World")
        print(cmd.log)
    """

    def __init__(self, *, verbose: bool = False):
        self._cwd: str = os.getcwd()
        self._log_entries: list[dict] = []
        self.verbose = verbose

    # ------------------------------------------------------------------ #
    #  Directory management                                                #
    # ------------------------------------------------------------------ #

    def cd(self, path: str) -> "CommandRunner":
        """
        Change the working directory used by subsequent :meth:`run` calls.

        The path is expanded (``~`` and environment variables) and resolved
        to an absolute path.

        :param path: Target directory (absolute or relative, supports ~ and env vars).
        :raises ValueError: If the directory does not exist.
        :returns: ``self`` — calls can be chained: ``cmd.cd("/tmp").run("ls")``.
        """
        expanded = os.path.expandvars(os.path.expanduser(path))
        resolved = os.path.abspath(expanded)

        if not os.path.isdir(resolved):
            raise ValueError(f"[cmdrun] Directory not found: '{resolved}'")

        self._cwd = resolved
        self._append_log(command=f"cd {path}", stdout="", stderr="", returncode=0, cwd=self._cwd)

        if self.verbose:
            print(_c(f"  → cwd: {self._cwd}", Fore.CYAN if _HAS_COLOR else ""))

        return self

    @property
    def cwd(self) -> str:
        """Current working directory."""
        return self._cwd

    # ------------------------------------------------------------------ #
    #  Command execution                                                   #
    # ------------------------------------------------------------------ #

    def run(
        self,
        command: Union[str, list[str]],
        *,
        timeout: Optional[float] = None,
        encoding: str = "utf-8",
        raise_on_error: bool = False,
        env: Optional[dict] = None,
    ) -> "CommandResult":
        """
        Execute *command* in the current working directory.

        :param command: Command to execute. Either a string (``"pip install numpy"``)
            or a list of arguments (``["pip", "install", "numpy"]``).
        :param timeout: Seconds before the command is forcibly terminated.
        :param encoding: Output encoding (default: ``utf-8``).
        :param raise_on_error: If ``True``, raise :class:`RuntimeError` on non-zero exit.
        :param env: Extra environment variables merged with the current environment.
        :returns: :class:`CommandResult` with ``.stdout``, ``.stderr``, ``.returncode``.
        """
        # Normalize command
        # On Windows always use shell=True so built-in commands (echo, dir, etc.)
        # work correctly whether the user passes a string or a list.
        is_windows = sys.platform == "win32"
        if isinstance(command, list):
            display_cmd = " ".join(command)
            command = display_cmd if is_windows else command
        else:
            display_cmd = command
        use_shell = True if is_windows else isinstance(command, str)

        merged_env = {**os.environ, **(env or {})}

        if self.verbose:
            print(_c(f"  $ {display_cmd}", Fore.YELLOW if _HAS_COLOR else ""))

        try:
            proc = subprocess.run(
                command,
                shell=use_shell,
                cwd=self._cwd,
                capture_output=True,
                text=True,
                encoding=encoding,
                errors="replace",
                timeout=timeout,
                env=merged_env,
            )
        except subprocess.TimeoutExpired as exc:
            stdout = (exc.stdout or "")
            stderr = f"[cmdrun] Command timed out after {timeout}s\n{exc.stderr or ''}"
            self._append_log(command=display_cmd, stdout=stdout, stderr=stderr, returncode=-1, cwd=self._cwd)
            if self.verbose:
                print(_c(f"  ✗ timed out", Fore.RED if _HAS_COLOR else ""))
            if raise_on_error:
                raise RuntimeError(f"[cmdrun] Command timed out: {display_cmd}") from exc
            return CommandResult(command=display_cmd, stdout=stdout, stderr=stderr, returncode=-1, cwd=self._cwd)

        self._append_log(
            command=display_cmd,
            stdout=proc.stdout,
            stderr=proc.stderr,
            returncode=proc.returncode,
            cwd=self._cwd,
        )

        if self.verbose:
            status_icon = "✓" if proc.returncode == 0 else "✗"
            color = Fore.GREEN if _HAS_COLOR and proc.returncode == 0 else (Fore.RED if _HAS_COLOR else "")
            print(_c(f"  {status_icon} exit: {proc.returncode}", color))
            if proc.stdout.strip():
                print(_indent(proc.stdout.rstrip(), "    "))
            if proc.stderr.strip():
                print(_c(_indent(proc.stderr.rstrip(), "    "), Fore.RED if _HAS_COLOR else ""))

        if raise_on_error and proc.returncode != 0:
            raise RuntimeError(
                f"[cmdrun] Command failed (exit {proc.returncode}): {display_cmd}\n{proc.stderr}"
            )

        return CommandResult(
            command=display_cmd,
            stdout=proc.stdout,
            stderr=proc.stderr,
            returncode=proc.returncode,
            cwd=self._cwd,
        )

    # ------------------------------------------------------------------ #
    #  Logging                                                             #
    # ------------------------------------------------------------------ #

    @property
    def log(self) -> str:
        """
        Human-readable string with the full history of every :meth:`cd` and
        :meth:`run` call, including timestamps, exit codes, stdout, and stderr.
        """
        if not self._log_entries:
            return "(no commands executed yet)"

        lines = []
        for i, entry in enumerate(self._log_entries, start=1):
            header = f"[{i}] {entry['timestamp']}  |  cwd: {entry['cwd']}"
            cmd_line = f"    $ {entry['command']}"
            exit_line = f"    exit: {entry['returncode']}"

            if _HAS_COLOR:
                header = _c(header, Fore.CYAN)
                cmd_line = _c(cmd_line, Fore.YELLOW)
                exit_color = Fore.GREEN if entry["returncode"] == 0 else Fore.RED
                exit_line = _c(exit_line, exit_color)

            lines.append(f"{header}\n{cmd_line}\n{exit_line}")

            if entry["stdout"].strip():
                lines.append(f"    stdout:\n{_indent(entry['stdout'].rstrip(), '    ')}")
            if entry["stderr"].strip():
                stderr_text = f"    stderr:\n{_indent(entry['stderr'].rstrip(), '    ')}"
                lines.append(_c(stderr_text, Fore.RED) if _HAS_COLOR else stderr_text)

            lines.append("")

        return "\n".join(lines).rstrip()

    @property
    def log_entries(self) -> list[dict]:
        """
        Raw log as a list of dicts for programmatic access.

        Each dict contains: ``timestamp``, ``command``, ``stdout``,
        ``stderr``, ``returncode``, ``cwd``.
        """
        return list(self._log_entries)

    def save_log(self, path: str, *, fmt: str = "txt") -> str:
        """
        Export the log to a file.

        :param path: Destination file path.
        :param fmt: ``"txt"`` (default) or ``"json"``.
        :returns: Resolved absolute path of the written file.
        :raises ValueError: If *fmt* is not ``"txt"`` or ``"json"``.
        """
        fmt = fmt.lower()
        if fmt not in ("txt", "json"):
            raise ValueError(f"[cmdrun] Unknown format '{fmt}'. Use 'txt' or 'json'.")

        resolved = os.path.abspath(os.path.expandvars(os.path.expanduser(path)))

        with open(resolved, "w", encoding="utf-8") as fh:
            if fmt == "json":
                json.dump(self._log_entries, fh, indent=2, ensure_ascii=False)
            else:
                # Plain text — strip ANSI codes for clean file output
                fh.write(_strip_ansi(self.log))

        return resolved

    def clear_log(self) -> None:
        """Erase all log entries."""
        self._log_entries.clear()

    # ------------------------------------------------------------------ #
    #  Internals                                                           #
    # ------------------------------------------------------------------ #

    def _append_log(self, *, command, stdout, stderr, returncode, cwd) -> dict:
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "command": command,
            "stdout": stdout,
            "stderr": stderr,
            "returncode": returncode,
            "cwd": cwd,
        }
        self._log_entries.append(entry)
        return entry

    def __repr__(self) -> str:
        return f"CommandRunner(cwd={self._cwd!r}, entries={len(self._log_entries)}, verbose={self.verbose})"


# ------------------------------------------------------------------ #
#  Result object                                                       #
# ------------------------------------------------------------------ #

class CommandResult:
    """
    Returned by :meth:`CommandRunner.run`.

    Attributes:
        command (str): The command that was executed.
        stdout (str): Standard output.
        stderr (str): Standard error.
        returncode (int): Exit code (0 = success).
        cwd (str): Directory where the command ran.
        ok (bool): ``True`` when ``returncode == 0``.
    """

    __slots__ = ("command", "stdout", "stderr", "returncode", "cwd")

    def __init__(self, *, command, stdout, stderr, returncode, cwd):
        self.command = command
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode
        self.cwd = cwd

    @property
    def ok(self) -> bool:
        """``True`` if the command exited with code 0."""
        return self.returncode == 0

    def __bool__(self) -> bool:
        return self.ok

    def __repr__(self) -> str:
        status = "ok" if self.ok else f"exit={self.returncode}"
        return f"CommandResult({status}, cmd={self.command!r})"


# ------------------------------------------------------------------ #
#  Helpers                                                             #
# ------------------------------------------------------------------ #

def _indent(text: str, prefix: str) -> str:
    return "\n".join(prefix + line for line in text.splitlines())


def _strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences for plain-text file output."""
    import re
    return re.sub(r"\x1b\[[0-9;]*m", "", text)