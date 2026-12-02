#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Register map module tests
"""

import json

import pytest
from marauder_register import config, MarauderError, Register, BitField, RegisterMap
import copy


def test_create():
    """Test of a register map creation."""
    name = 'reg_a'
    description = 'Register A'
    address = 0x4
    reg = Register(name, description, address)
    reg.add_bitfields([
        BitField('bf_a', 'Bit field A', lsb=0),
        BitField('bf_b', 'Bit field B', lsb=1)
    ])
    rmap = RegisterMap()
    rmap.add_registers(reg)
    print(repr(rmap))
    print(rmap)
    assert rmap['reg_a'] == reg


def test_create_with_config():
    """Test of a register map creation with a global configuration."""
    globcfg = config.default_globcfg()
    globcfg['data_width'] = 64
    rmap = RegisterMap(globcfg)
    assert rmap.globcfg['data_width'] == 64
    # missing keys fall back to defaults
    rmap = RegisterMap({'data_width': 16})
    assert rmap.globcfg['data_width'] == 16
    assert rmap.globcfg['address_width'] == 16
    # unknown keys are ignored, but wrong values are not
    with pytest.raises(MarauderError):
        RegisterMap({'data_width': 'wrong'})


def test_config_copy():
    """Test that a register map stores its own copy of a global configuration."""
    globcfg = config.default_globcfg()
    rmap = RegisterMap(globcfg)
    globcfg['data_width'] = 1024  # must not affect the register map
    assert rmap.globcfg['data_width'] == 32


def test_eq():
    """Test of equality comparision of register maps."""
    reg = Register('reg_a', 'Register A', 0x4)
    reg.add_bitfields([
        BitField('bf_a', 'Bit field A', lsb=0),
        BitField('bf_b', 'Bit field B', lsb=1)
    ])
    rmap1 = RegisterMap()
    rmap1.add_registers(reg)
    rmap2 = copy.deepcopy(rmap1)
    assert rmap1 == rmap2


def test_ne():
    """Test of non equality comparision of register maps."""
    reg = Register('reg_a', 'Register A', 0x4)
    reg.add_bitfields([
        BitField('bf_a', 'Bit field A', lsb=0),
        BitField('bf_b', 'Bit field B', lsb=1)
    ])
    rmap1 = RegisterMap()
    rmap1.add_registers(reg)
    rmap2 = copy.deepcopy(rmap1)
    rmap2['reg_a']['bf_b'].reset = 1
    assert rmap1 != rmap2


def test_add_registers():
    """Test of adding several registers to a map"""
    reg_a = Register('reg_a', 'Register A', 0x8)
    reg_b = Register('reg_b', 'Register B', 0xC)
    rmap = RegisterMap()
    rmap.add_registers([reg_a, reg_b])
    assert rmap[0] == reg_a
    assert rmap['reg_a'] == reg_a
    assert rmap[1] == reg_b
    assert rmap['reg_b'] == reg_b


def test_reg_name_conflict():
    """Test of adding register with a name that already present in a map."""
    rmap = RegisterMap()
    rmap.add_registers(Register('reg_a', 'Register A', 0x8))
    with pytest.raises(MarauderError):
        rmap.add_registers(Register('reg_a', 'Register A copypaste', 0x8))


def test_reg_no_addr_first():
    """Test of adding first register with no address to a map"""
    rmap = RegisterMap()
    with pytest.raises(MarauderError):
        rmap.add_registers(Register('reg_a', 'Register A'))


def test_reg_no_addr_no_incr():
    """Test of adding register with no address to a map when address auto increment is deisabled."""
    rmap = RegisterMap()
    rmap.add_registers(Register('reg_a', 'Register A', 0x0))
    with pytest.raises(MarauderError):
        rmap.add_registers(Register('reg_b', 'Register B'))


def test_reg_addr_align_data_width():
    """Test of adding register with address not aligned to a proper value (based on a data width)."""
    globcfg = config.default_globcfg()
    globcfg['address_alignment'] = 'data_width'
    globcfg['data_width'] = 32
    rmap = RegisterMap(globcfg)
    with pytest.raises(MarauderError):
        rmap.add_registers(Register('reg_a', 'Register A', 0x2))


def test_reg_addr_align_custom():
    """Test of adding register with address not aligned to a proper value (based on a custom value)."""
    globcfg = config.default_globcfg()
    globcfg['address_alignment'] = 128
    rmap = RegisterMap(globcfg)
    with pytest.raises(MarauderError):
        rmap.add_registers(Register('reg_a', 'Register A', 0x4))


def test_reg_addr_align_none():
    """Test of adding register with address not aligned to a proper value (based on a custom value)."""
    globcfg = config.default_globcfg()
    globcfg['address_alignment'] = 'none'
    globcfg['data_width'] = 32
    rmap = RegisterMap(globcfg)
    # no exception
    rmap.add_registers(Register('reg_a', 'Register A', 0x2))


def test_reg_addr_conflict():
    """Test of adding register with an address that already present in a map."""
    rmap = RegisterMap()
    rmap.add_registers(Register('reg_a', 'Register A', 0x0))
    with pytest.raises(MarauderError):
        rmap.add_registers(Register('reg_b', 'Register B', 0x0))


def test_reg_addr_order():
    """Test of adding registers and check that they are presented in ascending order in a map."""
    rmap = RegisterMap()
    rmap.add_registers(Register('reg_a', 'Register A', 0x0))
    rmap.add_registers(Register('reg_b', 'Register B', 0x10))
    rmap.add_registers(Register('reg_c', 'Register C', 0x4))
    rmap.add_registers(Register('reg_d', 'Register D', 0x14))
    assert rmap.reg_names == ['reg_a', 'reg_c', 'reg_b', 'reg_d']


def test_reg_addr_auto_incr_data_width():
    """Test of auto increment of a register's address based on interface data width."""
    globcfg = config.default_globcfg()
    globcfg['address_increment'] = 'data_width'
    globcfg['data_width'] = 64
    rmap = RegisterMap(globcfg)
    rmap.add_registers(Register('reg_a', 'Register A', 0x0))
    rmap.add_registers(Register('reg_b', 'Register B'))
    assert rmap['reg_b'].address == 0x8


def test_reg_addr_auto_incr_custom():
    """Test of auto increment of a register's address."""
    globcfg = config.default_globcfg()
    globcfg['address_alignment'] = 'none'
    globcfg['address_increment'] = 0x2
    rmap = RegisterMap(globcfg)
    rmap.add_registers(Register('reg_a', 'Register A', 0x0))
    rmap.add_registers(Register('reg_b', 'Register B'))
    assert rmap['reg_b'].address == 0x2


def test_reg_addr_auto_incr_align():
    """Test of alignment check of an auto incremented register's address."""
    globcfg = config.default_globcfg()
    globcfg['address_alignment'] = 0x4
    globcfg['address_increment'] = 0x2
    rmap = RegisterMap(globcfg)
    rmap.add_registers(Register('reg_a', 'Register A', 0x0))
    with pytest.raises(MarauderError):
        rmap.add_registers(Register('reg_b', 'Register B'))


def test_reg_unique():
    """All registers must have unique names"""
    rmap = RegisterMap()
    rmap.add_registers([
        Register('rega', 'Register A', 0x0),
        Register('regb', 'Register B', 0x4),
    ])
    rmap[1].name = 'rega'
    with pytest.raises(MarauderError):
        rmap.validate()


def test_read_txt_reset(tmpdir):
    """Test of reading a text table with empty hardware column but explicit reset value.

    Regression test: reset value was silently dropped in this case.
    """
    txt_path = str(tmpdir.join('regs.txt'))
    table = ('| Address | Name | Width | Access | Hardware | Reset | Description |\n'
             '| ------- | ---- | ----- | ------ | -------- | ----- | ----------- |\n'
             '| 0x0     | CTRL | 8     | rw     |          | 0x100 | Control     |\n')
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(table)
    rmap = RegisterMap()
    rmap.read_file(txt_path)
    assert rmap['CTRL'].bitfields[0].reset == 0x100


def test_read_broken_file(tmpdir):
    """Test that broken register map files raise MarauderError."""
    # bad yaml syntax
    yaml_path = str(tmpdir.join('regs.yaml'))
    with open(yaml_path, 'w', encoding='utf-8') as f:
        f.write('regmap: [broken')
    with pytest.raises(MarauderError):
        RegisterMap().read_file(yaml_path)
    # no 'regmap' key
    json_path = str(tmpdir.join('regs.json'))
    with open(json_path, 'w', encoding='utf-8') as f:
        f.write('{}')
    with pytest.raises(MarauderError):
        RegisterMap().read_file(json_path)
    # unknown extension
    with pytest.raises(MarauderError):
        RegisterMap().read_file(str(tmpdir.join('regs.blabla')))


def test_read_broken_structure(tmpdir):
    """Test that structurally broken (but parseable) register map files raise MarauderError."""
    # 'regmap' that is a dict instead of a list of registers
    yaml_path = str(tmpdir.join('regs.yaml'))
    with open(yaml_path, 'w', encoding='utf-8') as f:
        f.write('regmap:\n    name: ctrl\n')
    with pytest.raises(MarauderError):
        RegisterMap().read_file(yaml_path)
    # register without a 'bitfields' key
    json_path = str(tmpdir.join('regs.json'))
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({'regmap': [{'name': 'ctrl', 'description': 'test'}]}, f)
    with pytest.raises(MarauderError):
        RegisterMap().read_file(json_path)
    # non UTF-8 input file
    bin_path = tmpdir.join('regs_bad.yaml')
    bin_path.write_binary(b'regmap: [\xff\xfe]\n')
    with pytest.raises(MarauderError):
        RegisterMap().read_file(str(bin_path))


def test_bf_datawidth_conflict():
    """Wait exception when bf.msb value exceeds data width of a register map."""
    data_width = 32
    globcfg = config.default_globcfg()
    globcfg['data_width'] = data_width
    rmap = RegisterMap(globcfg)
    reg = Register('reg_a', 'Register A', 0x4)
    # standalone register allows any bit field
    reg.add_bitfields([
        BitField('bf_a', 'Bit field A', lsb=0),
        BitField('bf_b', 'Bit field B', lsb=16, width=30),
    ])
    # but bit fields musts fit into interface data width when register is added to a map
    assert reg['bf_b'].msb > data_width
    with pytest.raises(MarauderError):
        rmap.add_registers(reg)
