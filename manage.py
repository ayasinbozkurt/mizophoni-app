#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mizo_bdt.settings')

    # Monkey patch for duplicate converter registration issue
    try:
        from django.urls import converters
        import django.urls
        
        original_register_converter = converters.register_converter

        def safe_register_converter(converter, type_name):
            try:
                original_register_converter(converter, type_name)
            except ValueError:
                # Converter already registered, ignore
                pass

        converters.register_converter = safe_register_converter
        django.urls.register_converter = safe_register_converter
    except ImportError:
        pass

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
