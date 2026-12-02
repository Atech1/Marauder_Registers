#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Marauder exceptions.

All validation errors raise :class:`MarauderError` so that it can be caught
with a single except clause. It derives from :class:`ValueError` to stay
compatible with code that expected plain ``ValueError`` from the old
``raise`` based error paths.
"""


class MarauderError(ValueError):
    """Base class for all marauder_register errors."""
