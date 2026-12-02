#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Marauder is a control and status register (CSR) map generator for HDL projects.
It generates HDL code, documentation and other artifacts from CSR map description file.
"""

__title__ = "Marauder-register"
__description__ = "Control and status register (CSR) map generator for HDL projects."

__all__ = [
    "__version__",
    "config",
    "MarauderError",
    "EnumValue",
    "BitField",
    "Register",
    "RegisterMap",
    "generators",
]

from ._version import version as __version__

from . import config
from .exceptions import MarauderError
from .enum import EnumValue
from .bitfield import BitField
from .reg import Register
from .regmap import RegisterMap
from . import generators
