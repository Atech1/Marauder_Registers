#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Register map used by the HDL bench tests.

The map is built with the public Marauder API and is shared between the
pytest wrapper (which generates the RTL) and the cocotb test modules (which
know the expected register/bit field layout).
"""

from marauder_register import RegisterMap, Register, BitField


def make_rmap(globcfg):
    """Create the register map exercised by the HDL bench tests.

    :param globcfg: global configuration dictionary
    :type globcfg: dict
    :return: register map
    :rtype: :class:`marauder_register.RegisterMap`
    """
    rmap = RegisterMap(globcfg)
    rmap.add_registers(Register('REGRW', 'register rw', 0x0).add_bitfields([
        BitField("BFO", "bitfield o", width=3, lsb=1, access='rw', reset=5, hardware='o'),
        BitField("BFIOE", "bitfield ioe", width=4, lsb=4, access='rw', hardware='ioe'),
        BitField("BFIOEA", "bitfield ioa", width=2, lsb=8, access='rw', hardware='ioea'),
        BitField("BFOL", "bitfield ol", width=8, lsb=10, access='rw', hardware='ol'),
        BitField("BFOS", "bitfield os", width=1, lsb=18, access='rw', hardware='os'),
        BitField("BFOC", "bitfield oc", width=1, lsb=23, access='rw', hardware='oc'),
        BitField("BFN", "bitfield n", width=8, lsb=24, access='rw', hardware='n'),
    ]))
    rmap.add_registers(Register('REGRWQ', 'register rw queue', 0x4).add_bitfields([
        BitField("BFIOQ", "bitfield ioq", width=12, lsb=0, access='rw', hardware='q'),
    ]))
    rmap.add_registers(Register('REGRW1X', 'register rw1x', 0x8).add_bitfields([
        BitField("BFC", "bitfield rw1c s", width=1, lsb=1, access='rw1c', hardware='s'),
        BitField("BFS", "bitfield rw1s c", width=1, lsb=4, access='rw1s', reset=1, hardware='c'),
    ]))
    rmap.add_registers(Register('REGRO', 'register ro', 0x10).add_bitfields([
        BitField("BFI", "bitfield ro i", width=8, lsb=0, access='ro', hardware='i'),
        BitField("BFF", "bitfield ro f", width=4, lsb=8, access='ro', hardware='f', reset=13),
        BitField("BFIE", "bitfield ro ie", width=4, lsb=12, access='ro', hardware='ie'),
    ]))
    rmap.add_registers(Register('REGROC', 'register ro', 0x14).add_bitfields([
        BitField("BFIE", "bitfield roc ie", width=16, lsb=0, access='roc', hardware='ie'),
    ]))
    rmap.add_registers(Register('REGROQ', 'register ro queue', 0x20).add_bitfields([
        BitField("BFIQ", "bitfield ro iq", width=24, lsb=0, access='ro', hardware='q'),
    ]))
    rmap.add_registers(Register('REGROLX', 'register roll / rolh', 0x24).add_bitfields([
        BitField("BFLL", "bitfield roll i", width=1, lsb=0, access='roll', reset=1, hardware='i'),
        BitField("BFLH", "bitfield rolh i", width=1, lsb=16, access='rolh', hardware='i'),
        BitField("BFLLE", "bitfield roll ie", width=1, lsb=23, access='roll', reset=1, hardware='ie'),
        BitField("BFLHE", "bitfield rolh ie", width=1, lsb=28, access='rolh', hardware='ie'),
    ]))
    rmap.add_registers(Register('REGWO', 'register wo / wosc', 0x28).add_bitfields([
        BitField("BFWO", "bitfield wo o", width=4, lsb=8, access='wo', hardware='o'),
        BitField("BFSC", "bitfield wosc o", width=1, lsb=16, access='wosc', hardware='o'),
    ]))
    rmap.add_registers(Register('REGWOQ', 'register wo queue', 0x30).add_bitfields([
        BitField("BFOQ", "bitfield wo oq", width=24, lsb=0, access='wo', hardware='q'),
    ]))
    return rmap
