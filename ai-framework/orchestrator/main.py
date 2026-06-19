#!/usr/bin/env python3
"""AI Orchestrator - Entry point."""
from ui.cli import CLI


def main() -> None:
    cli = CLI()
    cli.run()


if __name__ == "__main__":
    main()
