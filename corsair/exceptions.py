#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Corsair exceptions.

All validation errors raise :class:`CorsairError` so that it can be caught
with a single except clause. It derives from :class:`ValueError` to stay
compatible with code that expected plain ``ValueError`` from the old
``raise`` based error paths.
"""


class CorsairError(ValueError):
    """Base class for all corsair errors."""
