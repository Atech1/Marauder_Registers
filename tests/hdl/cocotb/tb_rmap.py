#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""cocotb bench tests for the generated register map.

The test module is parameterized through environment variables set by the
pytest wrapper: MARAUDER_INTERFACE, MARAUDER_RESET, MARAUDER_DATA_WIDTH and
MARAUDER_ADDRESS_WIDTH.
"""

import os

import cocotb
from cocotb.triggers import RisingEdge, Timer

from marauder_register.cocotb_bench import Bench, field_get, sig_int
from hdl_rmap import make_rmap

INTERFACE = os.environ.get('MARAUDER_INTERFACE', 'apb')
RESET = os.environ.get('MARAUDER_RESET', 'sync_pos')
DATA_WIDTH = int(os.environ.get('MARAUDER_DATA_WIDTH', '32'))
ADDRESS_WIDTH = int(os.environ.get('MARAUDER_ADDRESS_WIDTH', '12'))
RMAP = make_rmap(dict(data_width=DATA_WIDTH,
                      address_width=ADDRESS_WIDTH,
                      register_reset=RESET))

# Hardware input defaults used by the original SystemVerilog testbench
BENCH_DEFAULTS = {
    ('REGROLX', 'BFLL', 'in'): 1,
    ('REGROLX', 'BFLLE', 'in'): 1,
}


def expect(cond, msg):
    assert cond, msg


async def next_cycle(bench):
    await bench.clk.rising()
    await Timer(1, unit='ps')


async def drive_inputs(bench, values):
    """Drive hardware inputs at a falling edge."""
    await bench.clk.falling()
    for reg, bf, suffix, value in values:
        bench.hw_set(reg, bf, suffix, value)


async def check_access_strobe(bench, strobe):
    await RisingEdge(strobe)
    await Timer(1, unit='ps')
    expect(sig_int(strobe) == 1, 'access strobe did not assert')
    await bench.clk.rising()
    await Timer(1, unit='ps')
    expect(sig_int(strobe) == 0, 'access strobe did not deassert')


async def test_rw_sequence(bench):
    rmap = bench.rmap
    clk = bench.clk

    # REGRW.BFO - read/write with hardware output
    reg = rmap['REGRW']
    bf = reg['BFO']
    addr = reg.address
    data = await bench.master.read(addr)
    expect(data == reg.reset, 'REGRW reset value mismatch: %#x' % data)
    expect(field_get(data, bf) == bf.reset, 'REGRW.BFO reset mismatch')
    await bench.master.write(addr, 3 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 3, 'REGRW.BFO output mismatch after write')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 3, 'REGRW.BFO readback mismatch')

    # REGRW.BFIOE - hardware input with enable
    bf = reg['BFIOE']
    await bench.master.write(addr, 10 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 10, 'REGRW.BFIOE output mismatch after write')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 10, 'REGRW.BFIOE readback mismatch')
    await drive_inputs(bench, [(reg, bf, 'en', 1), (reg, bf, 'in', 12)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'en', 0)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 12, 'REGRW.BFIOE hardware update failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 12, 'REGRW.BFIOE hardware readback failed')

    # REGRW.BFIOEA - hardware input with enable and access strobes
    bf = reg['BFIOEA']
    await bench.master.write(addr, 2 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 2, 'REGRW.BFIOEA output mismatch after write')
    raccess = bench.sig(reg, bf, 'raccess')
    watcher = cocotb.start_soon(check_access_strobe(bench, raccess))
    data = await bench.master.read(addr)
    await watcher
    expect(field_get(data, bf) == 2, 'REGRW.BFIOEA readback mismatch')
    await drive_inputs(bench, [(reg, bf, 'en', 1), (reg, bf, 'in', 1)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'en', 0)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 1, 'REGRW.BFIOEA hardware update failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGRW.BFIOEA hardware readback failed')

    # REGRW.BFOL - hardware lock
    bf = reg['BFOL']
    await clk.falling()
    bench.hw_set(reg, bf, 'lock', 1)
    await bench.master.write(addr, 128 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) != 128, 'REGRW.BFOL locked write changed output')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) != 128, 'REGRW.BFOL locked write changed readback')
    await clk.falling()
    bench.hw_set(reg, bf, 'lock', 0)
    await bench.master.write(addr, 200 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 200, 'REGRW.BFOL unlocked write failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 200, 'REGRW.BFOL unlocked readback failed')

    # REGRW.BFOS - hardware set
    bf = reg['BFOS']
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRW.BFOS reset mismatch')
    await drive_inputs(bench, [(reg, bf, 'set', 1)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'set', 0)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 1, 'REGRW.BFOS set failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGRW.BFOS set readback failed')
    await bench.master.write(addr, 0)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 0, 'REGRW.BFOS write failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRW.BFOS write readback failed')

    # REGRW.BFOC - hardware clear
    bf = reg['BFOC']
    await bench.master.write(addr, 1 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 1, 'REGRW.BFOC write failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGRW.BFOC write readback failed')
    await drive_inputs(bench, [(reg, bf, 'clr', 1)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'clr', 0)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 0, 'REGRW.BFOC clear failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRW.BFOC clear readback failed')

    # REGRW.BFN - plain read/write with no hardware side
    bf = reg['BFN']
    await bench.master.write(addr, 200 << bf.lsb)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 200, 'REGRW.BFN readback failed')

    # REGRWQ.BFIOQ - read/write queue
    reg = rmap['REGRWQ']
    bf = reg['BFIOQ']
    addr = reg.address
    qwen = bench.sig(reg, bf, 'wen')
    qout = bench.sig(reg, bf, 'out')
    qwready = bench.sig(reg, bf, 'wready')
    qren = bench.sig(reg, bf, 'ren')
    qin = bench.sig(reg, bf, 'in')
    qrvalid = bench.sig(reg, bf, 'rvalid')
    await clk.falling()
    qwready.value = 1
    values = [(i + 200) * i for i in range(5)]
    received = []

    async def collect_writes(n):
        while len(received) < n:
            # Sample in the middle of the cycle; the write handshake happens
            # at the following rising edge.
            await clk.falling()
            await Timer(1, unit='ps')
            if sig_int(qwen) and sig_int(bench.dut.wready):
                await clk.rising()
                received.append(sig_int(qout))
                # Wait for the write request to be deasserted.
                while True:
                    await clk.falling()
                    await Timer(1, unit='ps')
                    if not sig_int(qwen):
                        break
                    await clk.rising()

    collector = cocotb.start_soon(collect_writes(5))
    for value in values:
        await bench.master.write(addr, value)
    await collector
    expect(received == values, 'REGRWQ write queue mismatch: %s' % received)

    async def respond_reads(n):
        for i in range(n):
            while True:
                await clk.falling()
                await Timer(1, unit='ps')
                if sig_int(qren):
                    break
            for _ in range(i + 1):
                await clk.rising()
            await clk.falling()
            qin.value = values[i]
            qrvalid.value = 1
            await clk.rising()
            await clk.falling()
            qrvalid.value = 0

    responder = cocotb.start_soon(respond_reads(5))
    for value in values:
        data = await bench.master.read(addr)
        expect(data == value, 'REGRWQ read queue mismatch: %#x != %#x' % (data, value))
    await responder

    # REGRW1X.BFC - read/write 1 to clear with hardware set
    reg = rmap['REGRW1X']
    bf = reg['BFC']
    addr = reg.address
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRW1X.BFC reset mismatch')
    await drive_inputs(bench, [(reg, bf, 'set', 1)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'set', 0)
    await next_cycle(bench)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGRW1X.BFC hardware set failed')
    await bench.master.write(addr, 1 << bf.lsb)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRW1X.BFC write one to clear failed')

    # REGRW1X.BFS - read/write 1 to set with hardware clear
    bf = reg['BFS']
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGRW1X.BFS reset mismatch')
    await drive_inputs(bench, [(reg, bf, 'clr', 1)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'clr', 0)
    await next_cycle(bench)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRW1X.BFS hardware clear failed')
    await bench.master.write(addr, 1 << bf.lsb)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGRW1X.BFS write one to set failed')


async def test_wo_sequence(bench):
    rmap = bench.rmap
    clk = bench.clk

    # REGWO.BFWO - write only with hardware output
    reg = rmap['REGWO']
    bf = reg['BFWO']
    addr = reg.address
    await bench.master.write(addr, 10 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 10, 'REGWO.BFWO output mismatch')
    data = await bench.master.read(addr)
    expect(data == 0, 'REGWO.BFWO read did not return zero')
    await bench.master.write(addr, 3 << bf.lsb)
    await next_cycle(bench)
    expect(bench.out(reg, bf) == 3, 'REGWO.BFWO second write failed')

    # REGWO.BFSC - write one self clear
    bf = reg['BFSC']
    out_sig = bench.sig(reg, bf, 'out')

    async def watch_self_clear():
        await RisingEdge(out_sig)
        await clk.rising()
        await clk.rising()
        await Timer(1, unit='ps')
        expect(sig_int(out_sig) == 0, 'REGWO.BFSC did not self clear')

    watcher = cocotb.start_soon(watch_self_clear())
    await bench.master.write(addr, 1 << bf.lsb)
    await watcher
    data = await bench.master.read(addr)
    expect(data == 0, 'REGWO.BFSC read did not return zero')

    # REGWOQ.BFOQ - write only queue
    reg = rmap['REGWOQ']
    bf = reg['BFOQ']
    addr = reg.address
    qwen = bench.sig(reg, bf, 'wen')
    qout = bench.sig(reg, bf, 'out')
    qwready = bench.sig(reg, bf, 'wready')
    await clk.falling()
    qwready.value = 1
    values = [(i + 4096) * i for i in range(5)]
    captured = []

    async def collect_writes(n):
        while len(captured) < n:
            await clk.falling()
            await Timer(1, unit='ps')
            if sig_int(qwen) and sig_int(qwready):
                await clk.rising()
                captured.append(sig_int(qout))
                while True:
                    await clk.falling()
                    await Timer(1, unit='ps')
                    if not sig_int(qwen):
                        break
                    await clk.rising()

    collector = cocotb.start_soon(collect_writes(6))
    for value in values:
        await bench.master.write(addr, value)

    # Backpressure the final write with wait states.
    await clk.falling()
    qwready.value = 0
    writer = cocotb.start_soon(bench.master.write(addr, 0xAABBCC))
    for _ in range(4):
        await clk.rising()
    await clk.falling()
    qwready.value = 1
    await writer
    await collector
    expect(captured == values + [0xAABBCC],
           'REGWOQ write queue mismatch: %s' % captured)


async def test_ro_sequence(bench):
    rmap = bench.rmap
    clk = bench.clk

    # REGRO.BFI - read only from hardware input
    reg = rmap['REGRO']
    bf = reg['BFI']
    addr = reg.address
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRO.BFI reset mismatch')
    await drive_inputs(bench, [(reg, bf, 'in', 100)])
    await next_cycle(bench)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 100, 'REGRO.BFI hardware update failed')
    await bench.master.write(addr, 200 << bf.lsb)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 100, 'REGRO.BFI write changed the value')

    # REGRO.BFIE - read only from hardware input with enable
    bf = reg['BFIE']
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGRO.BFIE reset mismatch')
    await drive_inputs(bench, [(reg, bf, 'in', 10)])
    await next_cycle(bench)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) != 10, 'REGRO.BFIE updated without enable')
    await drive_inputs(bench, [(reg, bf, 'en', 1), (reg, bf, 'in', 13)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'en', 0)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 13, 'REGRO.BFIE hardware update failed')
    await bench.master.write(addr, 9 << bf.lsb)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 13, 'REGRO.BFIE write changed the value')

    # REGRO.BFF - read only fixed value
    bf = reg['BFF']
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == bf.reset, 'REGRO.BFF reset mismatch')
    await bench.master.write(addr, 9 << bf.lsb)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == bf.reset, 'REGRO.BFF write changed the value')

    # REGROC.BFIE - read on clear
    reg = rmap['REGROC']
    bf = reg['BFIE']
    addr = reg.address
    await drive_inputs(bench, [(reg, bf, 'en', 1), (reg, bf, 'in', 13)])
    await clk.rising()
    await clk.falling()
    bench.hw_set(reg, bf, 'en', 0)
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 13, 'REGROC.BFIE hardware update failed')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROC.BFIE read on clear failed')

    # REGROQ.BFIQ - read only queue
    reg = rmap['REGROQ']
    bf = reg['BFIQ']
    addr = reg.address
    qren = bench.sig(reg, bf, 'ren')
    qin = bench.sig(reg, bf, 'in')
    qrvalid = bench.sig(reg, bf, 'rvalid')
    values = [(i + 4096) * i for i in range(1, 6)]
    await clk.falling()
    qin.value = values[0]
    qrvalid.value = 1

    async def respond_reads(n):
        for i in range(n):
            while True:
                await clk.falling()
                await Timer(1, unit='ps')
                if sig_int(qren):
                    break
            for _ in range(i + 1):
                await clk.rising()
            await clk.falling()
            if i != 0:
                qin.value = values[i]
                qrvalid.value = 1
            await clk.rising()
            await clk.falling()
            qrvalid.value = 0

    responder = cocotb.start_soon(respond_reads(5))
    for value in values:
        data = await bench.master.read(addr)
        expect(data == value, 'REGROQ read queue mismatch: %#x != %#x' % (data, value))
    await responder

    # REGROLX.BFLL - read on latch low
    reg = rmap['REGROLX']
    bf = reg['BFLL']
    addr = reg.address
    in_sig = bench.sig(reg, bf, 'in')
    ren_int = getattr(bench.dut, 'csr_regrolx_ren', None)
    expect(ren_int is not None,
           'Simulator does not expose internal signal csr_regrolx_ren')
    expect(sig_int(in_sig) == 1, 'REGROLX.BFLL input default mismatch')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLL initial read mismatch')
    await clk.falling()
    in_sig.value = 0
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLL latch low failed')
    # Keep the input low for one edge so the flop clears again, then release it.
    await clk.rising()
    await clk.falling()
    in_sig.value = 1
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLL did not stay low')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLL did not latch high again')

    async def latch_low_at_read(delay_edges, in_sig):
        await RisingEdge(ren_int)
        for _ in range(delay_edges):
            await clk.rising()
        await clk.falling()
        in_sig.value = 0
        await clk.rising()
        await clk.falling()
        in_sig.value = 1

    watcher = cocotb.start_soon(latch_low_at_read(0, in_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLL simultaneous read/latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLL latch was cleared by read')

    watcher = cocotb.start_soon(latch_low_at_read(1, in_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLL post-read latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLL post-read latch was cleared')

    # REGROLX.BFLH - read on latch high
    bf = reg['BFLH']
    in_sig = bench.sig(reg, bf, 'in')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLH initial read mismatch')
    await clk.falling()
    in_sig.value = 1
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLH latch high failed')
    await clk.rising()
    await clk.falling()
    in_sig.value = 0
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLH did not stay high')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLH did not latch low again')

    async def latch_high_at_read(delay_edges, in_sig):
        await RisingEdge(ren_int)
        for _ in range(delay_edges):
            await clk.rising()
        await clk.falling()
        in_sig.value = 1
        await clk.rising()
        await clk.falling()
        in_sig.value = 0

    watcher = cocotb.start_soon(latch_high_at_read(0, in_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLH simultaneous read/latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLH latch was cleared by read')

    watcher = cocotb.start_soon(latch_high_at_read(1, in_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLH post-read latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLH post-read latch was cleared')

    # REGROLX.BFLLE - read on latch low with enable
    bf = reg['BFLLE']
    in_sig = bench.sig(reg, bf, 'in')
    en_sig = bench.sig(reg, bf, 'en')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLLE initial read mismatch')
    # Latch without enable
    await clk.falling()
    in_sig.value = 0
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLLE latched without enable')
    # Latch with enable
    await clk.falling()
    en_sig.value = 1
    await clk.rising()
    await clk.falling()
    en_sig.value = 0
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLLE enable latch failed')
    # Check that it is stuck at zero
    await bench.hw_pulse(reg, bf, 'en', 1)
    await clk.falling()
    in_sig.value = 1
    en_sig.value = 1
    await clk.rising()
    await clk.falling()
    en_sig.value = 0
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLLE did not stay low')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLLE did not latch high again')

    async def latch_low_with_enable_at_read(delay_edges, in_sig, en_sig):
        await RisingEdge(ren_int)
        for _ in range(delay_edges):
            await clk.rising()
        await clk.falling()
        in_sig.value = 0
        en_sig.value = 1
        await clk.rising()
        await clk.falling()
        in_sig.value = 1
        en_sig.value = 0

    watcher = cocotb.start_soon(latch_low_with_enable_at_read(0, in_sig, en_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLLE simultaneous read/latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLLE latch was cleared by read')

    watcher = cocotb.start_soon(latch_low_with_enable_at_read(1, in_sig, en_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLLE post-read latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLLE post-read latch was cleared')

    # REGROLX.BFLHE - read on latch high with enable
    bf = reg['BFLHE']
    in_sig = bench.sig(reg, bf, 'in')
    en_sig = bench.sig(reg, bf, 'en')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLHE initial read mismatch')
    # Latch without enable
    await clk.falling()
    in_sig.value = 1
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLHE latched without enable')
    # Latch with enable
    await clk.falling()
    en_sig.value = 1
    await clk.rising()
    await clk.falling()
    en_sig.value = 0
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLHE enable latch failed')
    # Check that it is stuck at one
    await bench.hw_pulse(reg, bf, 'en', 1)
    await clk.falling()
    in_sig.value = 0
    en_sig.value = 1
    await clk.rising()
    await clk.falling()
    en_sig.value = 0
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLHE did not stay high')
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLHE did not latch low again')

    async def latch_high_with_enable_at_read(delay_edges, in_sig, en_sig):
        await RisingEdge(ren_int)
        for _ in range(delay_edges):
            await clk.rising()
        await clk.falling()
        in_sig.value = 1
        en_sig.value = 1
        await clk.rising()
        await clk.falling()
        in_sig.value = 0
        en_sig.value = 0

    watcher = cocotb.start_soon(latch_high_with_enable_at_read(0, in_sig, en_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLHE simultaneous read/latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLHE latch was cleared by read')

    watcher = cocotb.start_soon(latch_high_with_enable_at_read(1, in_sig, en_sig))
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 0, 'REGROLX.BFLHE post-read latch failed')
    await watcher
    data = await bench.master.read(addr)
    expect(field_get(data, bf) == 1, 'REGROLX.BFLHE post-read latch was cleared')


@cocotb.test()
async def test_rw(dut):
    bench = Bench(dut, INTERFACE, RESET, RMAP, hw_defaults=BENCH_DEFAULTS)
    await bench.start()
    await test_rw_sequence(bench)


@cocotb.test()
async def test_wo(dut):
    bench = Bench(dut, INTERFACE, RESET, RMAP, hw_defaults=BENCH_DEFAULTS)
    await bench.start()
    await test_wo_sequence(bench)


@cocotb.test()
async def test_ro(dut):
    bench = Bench(dut, INTERFACE, RESET, RMAP, hw_defaults=BENCH_DEFAULTS)
    await bench.start()
    await test_ro_sequence(bench)
