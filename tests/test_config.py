#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Configuration module tests.
"""

import pytest
from marauder_register import config, MarauderError, RegisterMap


def test_csrconfig(tmpdir):
    cfg_path = str(tmpdir.join('csrconfig'))
    globcfg = {
        "base_address": 0,
        "regmap_path": 'regs.json',
        "data_width": 32,
        "address_width": 12,
        "register_reset": "sync_pos",
        "address_increment": "none",
        "address_alignment": "data_width",
        "force_name_case": "none",
    }
    targets = {
        "target.a": {
            "generator": "a",
            "param_b": "b",
        },
        "target.b": {
            "generator": "a",
        },
    }
    config.write_csrconfig(cfg_path, globcfg, targets)
    test_globcfg, test_targets = config.read_csrconfig(cfg_path)
    assert test_targets == targets
    assert test_globcfg == globcfg


def test_globcfg_unknown_option():
    """Test that unknown options in a global configuration are rejected (typo protection)."""
    globcfg = config.default_globcfg()
    globcfg['data_widht'] = 64  # typo option
    with pytest.raises(MarauderError):
        config.validate_globcfg(globcfg)
    with pytest.raises(MarauderError):
        RegisterMap(globcfg)
    # 'regmap_path' is a special allowed option
    globcfg = config.default_globcfg()
    globcfg['regmap_path'] = 'regs.json'
    config.validate_globcfg(globcfg)
