#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""

import os
import sys


def main():
    """Run administrative tasks."""
    if sys.version_info < (3, 12):
        sys.exit(
            "Este projeto precisa do Python 3.12 ou mais novo (recomendado: 3.14). "
            f"O seu .venv usa o {sys.version.split()[0]}. "
            "Veja o README.md, parte 'Python antigo'."
        )
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
