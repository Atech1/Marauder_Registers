#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Tests for the generated register map using cocotb.

The generated RTL is exercised through a Python testbench (see
``tests/hdl/cocotb/tb_rmap.py``).  VHDL is validated with GHDL and NVC.
Verilog tests use Icarus Verilog and are skipped when it is not available.
Select a simulator with the ``SIM`` environment variable.
"""

import os
import shutil
import sys
from pathlib import Path

import pytest
from cocotb_tools.runner import get_runner

from marauder_register import config, generators

TEST_DIR = Path(__file__).resolve().parent
COCOTB_DIR = TEST_DIR / 'cocotb'

# Make the cocotb test modules and the shared register map importable in the
# simulator process.  cocotb builds PYTHONPATH from sys.path.
for path in (str(COCOTB_DIR), str(TEST_DIR.parents[1])):
    if path not in sys.path:
        sys.path.insert(0, path)

from hdl_rmap import make_rmap  # noqa: E402

DATA_WIDTH = 32
ADDRESS_WIDTH = 12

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
    # cocotb's GHDL VPI plugin does not load reliably with the UCRT64 GHDL
    # build on native Windows, so prefer NVC there.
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


def gen_rtl(tmpdir, interface, reset, hdl):
    """Generate the register map RTL under test."""
    globcfg = config.default_globcfg()
    globcfg['data_width'] = DATA_WIDTH
    globcfg['address_width'] = ADDRESS_WIDTH
    globcfg['register_reset'] = reset
    rmap = make_rmap(globcfg)

    if hdl == 'vhdl':
        regmap_path = Path(tmpdir) / 'regs.vhd'
        generators.Vhdl(rmap, str(regmap_path),
                         read_filler=0xdeadc0de, interface=interface).generate()
    else:
        regmap_path = Path(tmpdir) / 'regs.v'
        generators.Verilog(rmap, str(regmap_path),
                           read_filler=0xdeadc0de, interface=interface).generate()
    return regmap_path


def run_bench(tmpdir, sim, hdl, regmap_path, testcase=None, test_module='tb_rmap'):
    """Build the RTL and run a cocotb test module."""
    build_dir = Path(tmpdir) / 'sim_build'
    top = regmap_path.stem

    build_args = []
    if sim == 'verilator':
        # Keep internal signals visible for the roll/rolh tests.
        build_args = ['--public-flat-rw']

    runner = get_runner(sim)
    runner.build(
        sources=[str(regmap_path)],
        hdl_toplevel=top,
        build_dir=str(build_dir),
        build_args=build_args,
        timescale=('1ns', '1ps') if hdl == 'verilog' else None,
        always=True,
    )
    runner.test(
        test_module=test_module,
        hdl_toplevel=top,
        testcase=testcase,
        build_dir=str(build_dir),
        # Run from the build directory so GHDL/NVC find their libraries.
        test_dir=str(build_dir),
    )


@pytest.fixture(params=['apb', 'axil', 'amm', 'lb'])
def interface(request):
    return request.param


@pytest.fixture(params=['verilog', 'vhdl'])
def hdl(request):
    return request.param


@pytest.fixture(params=['sync_pos', 'sync_neg', 'async_pos', 'async_neg'])
def reset(request):
    return request.param


@pytest.mark.parametrize('tb', ['test_rw', 'test_ro', 'test_wo'])
def test_rmap(tmp_path, monkeypatch, tb, interface, reset, hdl):
    sim = select_simulator(hdl)
    skip_unavailable(sim, hdl)

    regmap_path = gen_rtl(tmp_path, interface, reset, hdl)
    monkeypatch.setenv('MARAUDER_INTERFACE', interface)
    monkeypatch.setenv('MARAUDER_RESET', reset)
    monkeypatch.setenv('MARAUDER_DATA_WIDTH', str(DATA_WIDTH))
    monkeypatch.setenv('MARAUDER_ADDRESS_WIDTH', str(ADDRESS_WIDTH))
    run_bench(tmp_path, sim, hdl, regmap_path, tb)


def test_generated_bench(tmp_path, interface, reset, hdl):
    """Generate and run a cocotb bench for the register map."""
    sim = select_simulator(hdl)
    skip_unavailable(sim, hdl)

    regmap_path = gen_rtl(tmp_path, interface, reset, hdl)
    globcfg = config.default_globcfg()
    globcfg['data_width'] = DATA_WIDTH
    globcfg['address_width'] = ADDRESS_WIDTH
    globcfg['register_reset'] = reset
    rmap = make_rmap(globcfg)
    tb_path = tmp_path / 'regs_tb.py'
    generators.CocotbBench(rmap, str(tb_path), interface=interface).generate()
    # Make the generated module importable in the simulator process.
    sys.path.insert(0, str(tmp_path))
    run_bench(tmp_path, sim, hdl, regmap_path, test_module=tb_path.stem)
