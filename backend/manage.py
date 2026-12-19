#!/usr/bin/env python
"""Django's command-line entry point."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Is it installed and is your virtual "
            "environment active? See the README for the install steps."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
