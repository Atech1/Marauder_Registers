#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Tests for the generated bus-to-Local-Bus bridges using cocotb."""

import os
import shutil
import sys
from pathlib import Path

import pytest
from cocotb_tools.runner import get_runner

from marauder_register import config, generators

TEST_DIR = Path(__file__).resolve().parent
COCOTB_DIR = TEST_DIR / 'cocotb'

for path in (str(COCOTB_DIR), str(TEST_DIR.parents[1])):
    if path not in sys.path:
        sys.path.insert(0, path)

SIMULATOR = os.environ.get('SIM') or os.environ.get('MARAUDER_SIM')
SIM_EXECUTABLES = {
    'icarus': 'iverilog',
    'verilator': 'verilator',
    'ghdl': 'ghdl',
    'nvc': 'nvc',
}
VERILOG_SIMULATORS = {'icarus', 'verilator'}
VHDL_SIMULATORS = {'ghdl', 'nvc'}


def select_simulator(hdl):
    """Pick a simulator for the requested HDL."""
    if SIMULATOR:
        return SIMULATOR
    if hdl == 'verilog':
        return 'icarus'
    if os.name == 'nt' and shutil.which('nvc'):
        return 'nvc'
    return 'ghdl'


def skip_unavailable(sim, hdl):
    """Skip the test when the selected simulator cannot run this HDL."""
    allowed = VERILOG_SIMULATORS if hdl == 'verilog' else VHDL_SIMULATORS
    if sim not in allowed:
        pytest.skip("simulator '%s' does not support %s" % (sim, hdl))
    executable = SIM_EXECUTABLES.get(sim)
    if executable is None:
        pytest.skip("unsupported simulator '%s'" % sim)
    if shutil.which(executable) is None:
        pytest.skip("simulator executable '%s' not found in PATH" % executable)


def make_globcfg(reset=None):
    """Create a global configuration for bridge generation."""
    globcfg = config.default_globcfg()
    if reset is not None:
        globcfg['register_reset'] = reset
    return globcfg


def gen_bridge(tmpdir, bridge, reset, hdl):
    globcfg = make_globcfg(reset)
    if hdl == 'vhdl':
        bridge_path = Path(tmpdir) / ('%s2lb.vhd' % bridge)
        generators.LbBridgeVhdl(path=str(bridge_path), bridge_type=bridge,
                                globcfg=globcfg).generate()
    else:
        bridge_path = Path(tmpdir) / ('%s2lb.v' % bridge)
        generators.LbBridgeVerilog(path=str(bridge_path), bridge_type=bridge,
                                   globcfg=globcfg).generate()
    return bridge_path


def run_bench(tmpdir, sim, hdl, bridge_path):
    build_dir = Path(tmpdir) / 'sim_build'
    top = bridge_path.stem

    build_args = []
    if sim == 'verilator':
        build_args = ['--public-flat-rw']

    runner = get_runner(sim)
    runner.build(
        sources=[str(bridge_path)],
        hdl_toplevel=top,
        build_dir=str(build_dir),
        build_args=build_args,
        timescale=('1ns', '1ps') if hdl == 'verilog' else None,
        always=True,
    )
    runner.test(
        test_module='tb_bridge',
        hdl_toplevel=top,
        build_dir=str(build_dir),
        test_dir=str(build_dir),
    )


@pytest.fixture(params=['apb', 'axil', 'amm'])
def bridge(request):
    return request.param


@pytest.fixture(params=['verilog', 'vhdl'])
def hdl(request):
    return request.param


@pytest.fixture(params=['sync_pos', 'sync_neg', 'async_pos', 'async_neg'])
def reset(request):
    return request.param


def test_lb_bridge(tmp_path, monkeypatch, bridge, reset, hdl):
    sim = select_simulator(hdl)
    skip_unavailable(sim, hdl)

    bridge_path = gen_bridge(tmp_path, bridge, reset, hdl)
    monkeypatch.setenv('MARAUDER_BRIDGE', bridge)
    monkeypatch.setenv('MARAUDER_RESET', reset)
    run_bench(tmp_path, sim, hdl, bridge_path)
