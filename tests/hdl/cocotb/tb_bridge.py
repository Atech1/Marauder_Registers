#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""cocotb bench tests for the generated bus-to-Local-Bus bridges.

Parameterized through MARAUDER_BRIDGE (apb, axil, amm) and MARAUDER_RESET.
"""

import os

import cocotb

from marauder_register.cocotb_bench import BridgeBench

BRIDGE = os.environ.get('MARAUDER_BRIDGE', 'apb')
RESET = os.environ.get('MARAUDER_RESET', 'sync_pos')


def expect(cond, msg):
    assert cond, msg


@cocotb.test()
async def test_bridge(dut):
    bench = BridgeBench(dut, BRIDGE, RESET)
    await bench.start()
    clk = bench.clk
    slave = bench.slave

    # Simple write
    addr = 0x0004
    data = 0xdeadbeef
    await bench.master.write(addr, data)
    expect(slave.writes[-1] == (addr, data, 0xf),
           'simple write mismatch: %s' % (slave.writes[-1],))

    # Write with byte strobes
    addr = 0x00c
    data = 0xcafebabe
    strb = 0b0110
    await bench.master.write(addr, data, strb)
    expect(slave.writes[-1] == (addr, data, strb),
           'strobe write mismatch: %s' % (slave.writes[-1],))

    # Write with wait states
    addr = 0x010
    data = 0x0acce55
    await clk.falling()
    slave.dut.wready.value = 0
    writer = cocotb.start_soon(bench.master.write(addr, data))
    for _ in range(800):
        await clk.rising()
    await clk.falling()
    slave.dut.wready.value = 1
    await writer
    expect(slave.writes[-1] == (addr, data, 0xf),
           'wait-state write mismatch: %s' % (slave.writes[-1],))

    # Read with one wait state
    addr = 0x014
    responder = cocotb.start_soon(slave.handle_read(addr, 1))
    data = await bench.master.read(addr)
    await responder
    expect(data == 0xc0debabe, 'read mismatch: %#x' % data)

    # Read with zero latency
    responder = cocotb.start_soon(slave.handle_read(addr, 0))
    data = await bench.master.read(addr)
    await responder
    expect(data == 0xc0debabe, 'zero-latency read mismatch: %#x' % data)

    # Read with five wait states
    addr = 0x008
    responder = cocotb.start_soon(slave.handle_read(addr, 5))
    data = await bench.master.read(addr)
    await responder
    expect(data == 0xdeadbeef, 'wait-state read mismatch: %#x' % data)
