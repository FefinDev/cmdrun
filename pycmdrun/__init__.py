"""
cmdrun — Run shell commands with persistent directory context, full logging,
color output, and export support.

Quick start::

    from cmdrun import cmd

    cmd.cd("/tmp")
    cmd.run("echo Hello")
    cmd.run(["pip", "install", "numpy"])
    print(cmd.log)
    cmd.save_log("session.json", fmt="json")

Verbose mode (prints each command and result in real time)::

    from cmdrun import CommandRunner
    cmd = CommandRunner(verbose=True)
"""

from .runner import CommandRunner, CommandResult

__version__ = "1.1.0"
__author__ = "Fede"
__all__ = ["cmd", "run", "CommandRunner", "CommandResult"]

# Default shared instance
cmd = CommandRunner()
run = cmd  # alias: `from cmdrun import run` also works