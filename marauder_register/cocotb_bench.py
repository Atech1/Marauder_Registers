#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Reusable cocotb bench infrastructure and generated-bench checks.

This module is imported by the repository's HDL tests and by testbenches
generated with the ``CocotbBench`` generator. It is not imported from
:mod:`marauder_register` itself, so cocotb remains an optional test
dependency.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from cocotb.utils import get_sim_time

CLOCK_PERIOD_NS = 10


def sig_int(sig):
    """Read a cocotb signal as a Python integer (unknown values read as 0)."""
    try:
        return int(sig.value)
    except ValueError:
        return 0


def field_get(data, bf):
    """Extract a bit field value from a register value."""
    return (data >> bf.lsb) & ((1 << bf.width) - 1)


def field_mask(bf):
    """Return the mask of a bit field (not shifted by its LSB)."""
    return (1 << bf.width) - 1


def expect(cond, msg):
    """Assertion helper used by the generic register checks."""
    assert cond, msg


class SignalClock:
    """Clock abstraction backed by a DUT clock signal."""

    def __init__(self, sig):
        self.sig = sig

    async def rising(self):
        await RisingEdge(self.sig)

    async def falling(self):
        await FallingEdge(self.sig)


class VirtualClock:
    """Free-running clock for DUTs without a clock port (combinational APB bridge).

    Edges are generated on a period grid: the first rising edge in a period is
    at ``period/2`` and the falling edge at the period boundary.  This matches
    the clock used by :class:`SignalClock` closely enough for the bus BFMs.
    """

    def __init__(self, period_ns=CLOCK_PERIOD_NS):
        self.period_ps = int(period_ns * 1000)
        self.rise_phase_ps = self.period_ps // 2

    def _delay(self, phase_ps):
        now_ps = int(round(get_sim_time(unit='ps')))
        delay = (phase_ps - (now_ps % self.period_ps)) % self.period_ps
        return delay or self.period_ps

    async def rising(self):
        await Timer(self._delay(self.rise_phase_ps), unit='ps')

    async def falling(self):
        await Timer(self._delay(0), unit='ps')


class LbMaster:
    """Local Bus master BFM."""

    def __init__(self, dut, clk):
        self.dut = dut
        self.clk = clk

    async def _handshake(self, valid, ready, capture=None):
        while True:
            await Timer(1, unit='ps')
            if sig_int(valid) and sig_int(ready):
                data = sig_int(capture) if capture is not None else None
                await self.clk.rising()
                return data
            await self.clk.rising()
            await self.clk.falling()

    async def write(self, addr, data, strb=None):
        strb = (1 << len(self.dut.wstrb)) - 1 if strb is None else strb
        await self.clk.falling()
        self.dut.waddr.value = addr
        self.dut.wdata.value = data
        self.dut.wstrb.value = strb
        self.dut.wen.value = 1
        await self._handshake(self.dut.wen, self.dut.wready)
        await self.clk.falling()
        self.dut.wen.value = 0
        self.dut.waddr.value = 0
        self.dut.wdata.value = 0
        self.dut.wstrb.value = 0

    async def read(self, addr):
        await self.clk.falling()
        self.dut.raddr.value = addr
        self.dut.ren.value = 1
        data = await self._handshake(self.dut.ren, self.dut.rvalid, self.dut.rdata)
        await self.clk.falling()
        self.dut.ren.value = 0
        self.dut.raddr.value = 0
        return data


class ApbMaster:
    """APB master BFM."""

    def __init__(self, dut, clk):
        self.dut = dut
        self.clk = clk

    async def _handshake(self, ready, capture=None):
        while True:
            await Timer(1, unit='ps')
            if sig_int(self.dut.penable) and sig_int(ready):
                data = sig_int(capture) if capture is not None else None
                await self.clk.rising()
                return data
            await self.clk.rising()
            await self.clk.falling()

    async def write(self, addr, data, strb=None):
        strb = (1 << len(self.dut.pstrb)) - 1 if strb is None else strb
        await self.clk.falling()
        self.dut.paddr.value = addr
        self.dut.pwdata.value = data
        self.dut.pstrb.value = strb
        self.dut.pwrite.value = 1
        self.dut.psel.value = 1
        await self.clk.falling()
        self.dut.penable.value = 1
        await self._handshake(self.dut.pready)
        await self.clk.falling()
        self.dut.penable.value = 0
        self.dut.psel.value = 0
        self.dut.pwrite.value = 0
        self.dut.paddr.value = 0
        self.dut.pwdata.value = 0
        self.dut.pstrb.value = 0

    async def read(self, addr):
        await self.clk.falling()
        self.dut.paddr.value = addr
        self.dut.pwrite.value = 0
        self.dut.psel.value = 1
        await self.clk.falling()
        self.dut.penable.value = 1
        data = await self._handshake(self.dut.pready, self.dut.prdata)
        await self.clk.falling()
        self.dut.penable.value = 0
        self.dut.psel.value = 0
        self.dut.paddr.value = 0
        return data


class AxilMaster:
    """AXI-Lite master BFM."""

    def __init__(self, dut, clk):
        self.dut = dut
        self.clk = clk

    async def _handshake(self, valid, ready, capture=None):
        while True:
            await Timer(1, unit='ps')
            if sig_int(valid) and sig_int(ready):
                data = sig_int(capture) if capture is not None else None
                await self.clk.rising()
                return data
            await self.clk.rising()
            await self.clk.falling()

    async def write(self, addr, data, strb=None):
        strb = (1 << len(self.dut.axil_wstrb)) - 1 if strb is None else strb
        await self.clk.falling()
        self.dut.axil_awaddr.value = addr
        self.dut.axil_awprot.value = 0
        self.dut.axil_awvalid.value = 1
        await self._handshake(self.dut.axil_awvalid, self.dut.axil_awready)
        await self.clk.falling()
        self.dut.axil_awvalid.value = 0
        self.dut.axil_awaddr.value = 0
        self.dut.axil_wdata.value = data
        self.dut.axil_wstrb.value = strb
        self.dut.axil_wvalid.value = 1
        await self._handshake(self.dut.axil_wvalid, self.dut.axil_wready)
        await self.clk.falling()
        self.dut.axil_wvalid.value = 0
        self.dut.axil_wdata.value = 0
        self.dut.axil_wstrb.value = 0
        self.dut.axil_bready.value = 1
        await self._handshake(self.dut.axil_bvalid, self.dut.axil_bready)
        await self.clk.falling()
        self.dut.axil_bready.value = 0

    async def read(self, addr):
        await self.clk.falling()
        self.dut.axil_araddr.value = addr
        self.dut.axil_arprot.value = 0
        self.dut.axil_arvalid.value = 1
        await self._handshake(self.dut.axil_arvalid, self.dut.axil_arready)
        await self.clk.falling()
        self.dut.axil_arvalid.value = 0
        self.dut.axil_araddr.value = 0
        self.dut.axil_rready.value = 1
        data = await self._handshake(self.dut.axil_rvalid, self.dut.axil_rready,
                                     self.dut.axil_rdata)
        await self.clk.falling()
        self.dut.axil_rready.value = 0
        return data


class AmmMaster:
    """Avalon-MM master BFM."""

    def __init__(self, dut, clk):
        self.dut = dut
        self.clk = clk

    async def _wait_command(self):
        while True:
            await Timer(1, unit='ps')
            if not sig_int(self.dut.waitrequest):
                return
            await self.clk.rising()
            await self.clk.falling()

    async def write(self, addr, data, strb=None):
        strb = (1 << len(self.dut.byteenable)) - 1 if strb is None else strb
        await self.clk.falling()
        self.dut.address.value = addr
        self.dut.writedata.value = data
        self.dut.byteenable.value = strb
        self.dut.write.value = 1
        await self._wait_command()
        await self.clk.rising()
        await self.clk.falling()
        self.dut.write.value = 0
        self.dut.address.value = 0
        self.dut.writedata.value = 0
        self.dut.byteenable.value = 0

    async def read(self, addr):
        await self.clk.falling()
        self.dut.address.value = addr
        self.dut.read.value = 1
        await self._wait_command()
        await self.clk.rising()
        await self.clk.falling()
        self.dut.read.value = 0
        # Keep the address stable until the read response arrives: the AMM
        # core registers the read command and drives ren one cycle later.
        while True:
            await Timer(1, unit='ps')
            if sig_int(self.dut.readdatavalid):
                data = sig_int(self.dut.readdata)
                break
            await self.clk.rising()
            await self.clk.falling()
        await self.clk.rising()
        await self.clk.falling()
        self.dut.address.value = 0
        return data


MASTERS = {
    'lb': LbMaster,
    'apb': ApbMaster,
    'axil': AxilMaster,
    'amm': AmmMaster,
}


class Bench:
    """Register-map test bench: clock, reset, bus master and hardware ports.

    :param dut: cocotb DUT handle
    :param interface: one of ``lb``, ``apb``, ``axil``, ``amm``
    :param reset: register reset style from the global configuration
    :param rmap: :class:`marauder_register.RegisterMap` object
    :param hw_defaults: optional dictionary with hardware input defaults.
        Keys are ``(register_name, bitfield_name, signal_suffix)`` tuples.
    """

    def __init__(self, dut, interface, reset, rmap=None, hw_defaults=None):
        if interface not in MASTERS:
            raise ValueError("Unknown interface '%s'!" % interface)
        self.dut = dut
        self.interface = interface
        self.reset = reset
        self.reset_active = 1 if 'pos' in reset else 0
        self.rmap = rmap
        self.hw_defaults = dict(hw_defaults) if hw_defaults else {}
        self.clk = SignalClock(dut.clk)
        self.master = MASTERS[interface](dut, self.clk)
        self.driver = None

    def sig(self, reg, bf, suffix):
        """Get a DUT signal for a register/bit field hardware port."""
        return getattr(self.dut, 'csr_%s_%s_%s' % (reg.name.lower(),
                                                  bf.name.lower(), suffix))

    def has_sig(self, reg, bf, suffix):
        return hasattr(self.dut, 'csr_%s_%s_%s' % (reg.name.lower(),
                                                  bf.name.lower(), suffix))

    def out(self, reg, bf):
        return sig_int(self.sig(reg, bf, 'out'))

    def hw_set(self, reg, bf, suffix, value):
        self.sig(reg, bf, suffix).value = value

    def set_hw_defaults(self):
        """Set all hardware-side inputs to their bench defaults."""
        if self.rmap is None:
            return
        for reg in self.rmap:
            for bf in reg:
                for suffix in ('lock', 'en', 'clr', 'set', 'rvalid', 'in', 'wready'):
                    if self.has_sig(reg, bf, suffix):
                        self.sig(reg, bf, suffix).value = 0
        for (reg_name, bf_name, suffix), value in self.hw_defaults.items():
            reg = self.rmap[reg_name]
            bf = reg[bf_name]
            self.sig(reg, bf, suffix).value = value

    async def reset_dut(self):
        """Pulse reset and wait for the DUT to leave reset."""
        self.set_hw_defaults()
        self.dut.rst.value = self.reset_active
        for _ in range(5):
            await self.clk.falling()
        self.dut.rst.value = 1 - self.reset_active
        for _ in range(5):
            await self.clk.rising()

    async def start(self):
        """Start the clock and reset the DUT."""
        if self.driver is None:
            self.driver = Clock(self.dut.clk, CLOCK_PERIOD_NS, unit='ns')
            self.driver.start()
        await self.reset_dut()

    async def hw_pulse(self, reg, bf, suffix, value=1):
        """Drive a hardware input high for one clock cycle."""
        await self.clk.falling()
        self.hw_set(reg, bf, suffix, value)
        await self.clk.rising()
        await self.clk.falling()
        self.hw_set(reg, bf, suffix, 0)
        await self.clk.rising()


class LbSlave:
    """Local Bus slave model used to exercise the generated bridges."""

    def __init__(self, dut, clk):
        self.dut = dut
        self.clk = clk
        self.writes = []
        self._monitor = None

    async def start(self):
        await self.clk.falling()
        self.dut.wready.value = 1
        self.dut.rdata.value = 0
        self.dut.rvalid.value = 0
        self._monitor = cocotb.start_soon(self._monitor_writes())

    async def _monitor_writes(self):
        prev_hs = False
        while True:
            await self.clk.falling()
            await Timer(1, unit='ps')
            hs = sig_int(self.dut.wen) and sig_int(self.dut.wready)
            if hs and not prev_hs:
                self.writes.append((sig_int(self.dut.waddr),
                                    sig_int(self.dut.wdata),
                                    sig_int(self.dut.wstrb)))
            prev_hs = hs

    async def handle_read(self, addr, waitstates=1):
        """Respond to a Local Bus read request with a fixed latency."""
        values = {0x008: 0xdeadbeef, 0x014: 0xc0debabe}
        value = values.get(addr, 0)
        while True:
            await self.clk.falling()
            await Timer(1, unit='ps')
            if sig_int(self.dut.ren):
                break
        for _ in range(waitstates):
            await self.clk.rising()
        await self.clk.falling()
        self.dut.rdata.value = value
        self.dut.rvalid.value = 1
        await self.clk.rising()
        await self.clk.falling()
        self.dut.rdata.value = 0
        self.dut.rvalid.value = 0
        await self.clk.rising()
        await Timer(1, unit='ps')
        expect(sig_int(self.dut.ren) == 0,
               'Local Bus ren was not deasserted')


class BridgeBench:
    """Bridge test bench: clock, reset and a Local Bus slave."""

    def __init__(self, dut, bridge, reset):
        if bridge not in ('apb', 'axil', 'amm'):
            raise ValueError("Unknown bridge type '%s'!" % bridge)
        self.dut = dut
        self.bridge = bridge
        self.reset = reset
        self.has_reset = hasattr(dut, 'rst')
        self.has_clock = hasattr(dut, 'clk')
        self.reset_active = 1 if 'pos' in reset else 0
        self.clk = SignalClock(dut.clk) if self.has_clock else VirtualClock()
        self.master = MASTERS[bridge](dut, self.clk)
        self.slave = LbSlave(dut, self.clk)
        self.driver = None

    async def start(self):
        if self.has_clock and self.driver is None:
            self.driver = Clock(self.dut.clk, CLOCK_PERIOD_NS, unit='ns')
            self.driver.start()
        await self.slave.start()
        if self.has_reset:
            self.dut.rst.value = self.reset_active
            for _ in range(5):
                await self.clk.falling()
            self.dut.rst.value = 1 - self.reset_active
            for _ in range(5):
                await self.clk.rising()
        else:
            for _ in range(5):
                await self.clk.rising()


# ---------------------------------------------------------------------------
# Generic checks used by generated testbenches
# ---------------------------------------------------------------------------

def _has_read_queue(reg):
    return any('q' in bf.hardware and 'r' in bf.access for bf in reg)


async def _read_field(bench, reg, bf):
    data = await bench.master.read(reg.address)
    return field_get(data, bf)


async def _write_field(bench, reg, bf, value):
    await bench.master.write(reg.address,
                             (value & field_mask(bf)) << bf.lsb)
    await bench.clk.rising()


async def _drive_input(bench, reg, bf, value):
    value &= field_mask(bf)
    if 'e' in bf.hardware:
        await bench.clk.falling()
        bench.hw_set(reg, bf, 'en', 1)
        bench.hw_set(reg, bf, 'in', value)
        await bench.clk.rising()
        await bench.clk.falling()
        bench.hw_set(reg, bf, 'en', 0)
        await bench.clk.rising()
    else:
        await bench.clk.falling()
        bench.hw_set(reg, bf, 'in', value)
        await bench.clk.rising()
        await bench.clk.falling()


async def _check_rw_queue(bench, reg, bf):
    mask = field_mask(bf)
    count = min(4, 1 << bf.width)
    values = [(i + 1) & mask for i in range(count)]
    qwen = bench.sig(reg, bf, 'wen')
    qout = bench.sig(reg, bf, 'out')
    qwready = bench.sig(reg, bf, 'wready')
    qren = bench.sig(reg, bf, 'ren')
    qin = bench.sig(reg, bf, 'in')
    qrvalid = bench.sig(reg, bf, 'rvalid')
    await bench.clk.falling()
    qwready.value = 1
    received = []

    async def collect_writes():
        while len(received) < count:
            await bench.clk.falling()
            await Timer(1, unit='ps')
            if sig_int(qwen) and sig_int(bench.dut.wready):
                await bench.clk.rising()
                received.append(sig_int(qout))
                while True:
                    await bench.clk.falling()
                    await Timer(1, unit='ps')
                    if not sig_int(qwen):
                        break
                    await bench.clk.rising()

    collector = cocotb.start_soon(collect_writes())
    for value in values:
        await bench.master.write(reg.address, value << bf.lsb)
    await collector
    expect(received == values,
           '%s.%s write queue mismatch: %s' % (reg.name, bf.name, received))

    async def respond_reads():
        for i in range(count):
            while True:
                await bench.clk.falling()
                await Timer(1, unit='ps')
                if sig_int(qren):
                    break
            for _ in range(i + 1):
                await bench.clk.rising()
            await bench.clk.falling()
            qin.value = values[i]
            qrvalid.value = 1
            await bench.clk.rising()
            await bench.clk.falling()
            qrvalid.value = 0

    responder = cocotb.start_soon(respond_reads())
    for value in values:
        data = await bench.master.read(reg.address)
        expect(field_get(data, bf) == value,
               '%s.%s read queue mismatch: %#x != %#x' %
               (reg.name, bf.name, field_get(data, bf), value))
    await responder


async def _check_ro_queue(bench, reg, bf):
    mask = field_mask(bf)
    count = min(4, 1 << bf.width)
    values = [(i + 1) & mask for i in range(count)]
    qren = bench.sig(reg, bf, 'ren')
    qin = bench.sig(reg, bf, 'in')
    qrvalid = bench.sig(reg, bf, 'rvalid')
    await bench.clk.falling()
    qin.value = values[0]
    qrvalid.value = 1

    async def respond_reads():
        for i in range(count):
            while True:
                await bench.clk.falling()
                await Timer(1, unit='ps')
                if sig_int(qren):
                    break
            for _ in range(i + 1):
                await bench.clk.rising()
            await bench.clk.falling()
            if i != 0:
                qin.value = values[i]
                qrvalid.value = 1
            await bench.clk.rising()
            await bench.clk.falling()
            qrvalid.value = 0

    responder = cocotb.start_soon(respond_reads())
    for value in values:
        data = await bench.master.read(reg.address)
        expect(field_get(data, bf) == value,
               '%s.%s read queue mismatch: %#x != %#x' %
               (reg.name, bf.name, field_get(data, bf), value))
    await responder


async def _check_wo_queue(bench, reg, bf):
    mask = field_mask(bf)
    count = min(4, 1 << bf.width)
    values = [(i + 1) & mask for i in range(count)]
    qwen = bench.sig(reg, bf, 'wen')
    qout = bench.sig(reg, bf, 'out')
    qwready = bench.sig(reg, bf, 'wready')
    await bench.clk.falling()
    qwready.value = 1
    received = []

    async def collect_writes():
        while len(received) < count:
            await bench.clk.falling()
            await Timer(1, unit='ps')
            if sig_int(qwen) and sig_int(bench.dut.wready):
                await bench.clk.rising()
                received.append(sig_int(qout))
                while True:
                    await bench.clk.falling()
                    await Timer(1, unit='ps')
                    if not sig_int(qwen):
                        break
                    await bench.clk.rising()

    collector = cocotb.start_soon(collect_writes())
    for value in values:
        await bench.master.write(reg.address, value << bf.lsb)
    await collector
    expect(received == values,
           '%s.%s write queue mismatch: %s' % (reg.name, bf.name, received))
    expect(field_get(await bench.master.read(reg.address), bf) == 0,
           '%s.%s write queue read did not return zero' % (reg.name, bf.name))


async def _check_rw(bench, reg, bf):
    name = '%s.%s' % (reg.name, bf.name)
    mask = field_mask(bf)
    pattern = mask
    if 'i' in bf.hardware and 'e' not in bf.hardware:
        # The hardware input continuously drives this field, so a write is
        # immediately overwritten. Check the input path instead.
        await _drive_input(bench, reg, bf, pattern)
        if 'o' in bf.hardware:
            expect(bench.out(reg, bf) == pattern,
                   '%s hardware input output mismatch' % name)
        expect(await _read_field(bench, reg, bf) == pattern,
               '%s hardware input readback mismatch' % name)
        cocotb.log.warning('%s: write check skipped (continuous hardware input)', name)
        return
    await _write_field(bench, reg, bf, pattern)
    if 'o' in bf.hardware:
        expect(bench.out(reg, bf) == pattern, '%s output mismatch' % name)
    expect(await _read_field(bench, reg, bf) == pattern,
           '%s readback mismatch' % name)
    if 's' in bf.hardware:
        await _write_field(bench, reg, bf, 0)
        await bench.hw_pulse(reg, bf, 'set', 1)
        if 'o' in bf.hardware:
            expect(bench.out(reg, bf) == pattern, '%s set output mismatch' % name)
        expect(await _read_field(bench, reg, bf) == pattern,
               '%s set readback mismatch' % name)
    if 'c' in bf.hardware:
        await _write_field(bench, reg, bf, pattern)
        await bench.hw_pulse(reg, bf, 'clr', 1)
        if 'o' in bf.hardware:
            expect(bench.out(reg, bf) == 0, '%s clear output mismatch' % name)
        expect(await _read_field(bench, reg, bf) == 0,
               '%s clear readback mismatch' % name)
    if 'l' in bf.hardware:
        await _write_field(bench, reg, bf, pattern)
        await bench.clk.falling()
        bench.hw_set(reg, bf, 'lock', 1)
        await _write_field(bench, reg, bf, 0)
        if 'o' in bf.hardware:
            expect(bench.out(reg, bf) == pattern, '%s locked output mismatch' % name)
        expect(await _read_field(bench, reg, bf) == pattern,
               '%s locked readback mismatch' % name)
        await bench.clk.falling()
        bench.hw_set(reg, bf, 'lock', 0)
        await _write_field(bench, reg, bf, 0)
        if 'o' in bf.hardware:
            expect(bench.out(reg, bf) == 0, '%s unlocked output mismatch' % name)
        expect(await _read_field(bench, reg, bf) == 0,
               '%s unlocked readback mismatch' % name)
    if 'i' in bf.hardware and 'e' in bf.hardware:
        await _drive_input(bench, reg, bf, 0)
        if 'o' in bf.hardware:
            expect(bench.out(reg, bf) == 0, '%s enable output mismatch' % name)
        expect(await _read_field(bench, reg, bf) == 0,
               '%s enable readback mismatch' % name)


async def _check_rw1c(bench, reg, bf):
    name = '%s.%s' % (reg.name, bf.name)
    mask = field_mask(bf)
    if 's' in bf.hardware:
        await _write_field(bench, reg, bf, 0)
        await bench.hw_pulse(reg, bf, 'set', 1)
        expect(await _read_field(bench, reg, bf) == mask,
               '%s hardware set failed' % name)
    await _write_field(bench, reg, bf, mask)
    expect(await _read_field(bench, reg, bf) == 0,
           '%s write one to clear failed' % name)


async def _check_rw1s(bench, reg, bf):
    name = '%s.%s' % (reg.name, bf.name)
    mask = field_mask(bf)
    if 'c' in bf.hardware:
        await bench.hw_pulse(reg, bf, 'clr', 1)
        expect(await _read_field(bench, reg, bf) == 0,
               '%s hardware clear failed' % name)
    await _write_field(bench, reg, bf, mask)
    expect(await _read_field(bench, reg, bf) == mask,
           '%s write one to set failed' % name)


async def _check_ro(bench, reg, bf):
    name = '%s.%s' % (reg.name, bf.name)
    mask = field_mask(bf)
    if 'f' in bf.hardware:
        expect(await _read_field(bench, reg, bf) == bf.reset,
               '%s fixed value mismatch' % name)
        return
    if 'i' in bf.hardware:
        await _drive_input(bench, reg, bf, mask)
        expect(await _read_field(bench, reg, bf) == mask,
               '%s hardware input readback mismatch' % name)
        if bf.access == 'roc':
            if 'e' in bf.hardware:
                expect(await _read_field(bench, reg, bf) == 0,
                       '%s read on clear failed' % name)
            else:
                cocotb.log.warning('%s: read-on-clear check skipped '
                                   '(continuous hardware input)', name)
        return
    if bf.access == 'roc':
        expect(await _read_field(bench, reg, bf) == bf.reset,
               '%s reset mismatch' % name)
        expect(await _read_field(bench, reg, bf) == 0,
               '%s read on clear failed' % name)
    else:
        expect(await _read_field(bench, reg, bf) == bf.reset,
               '%s reset mismatch' % name)


async def _check_wo(bench, reg, bf):
    name = '%s.%s' % (reg.name, bf.name)
    mask = field_mask(bf)
    await _write_field(bench, reg, bf, mask)
    if bf.access == 'wo' and 'o' in bf.hardware:
        expect(bench.out(reg, bf) == mask, '%s output mismatch' % name)
    expect(await _read_field(bench, reg, bf) == 0,
           '%s read did not return zero' % name)


async def _check_latch(bench, reg, bf):
    name = '%s.%s' % (reg.name, bf.name)
    if 'i' not in bf.hardware:
        cocotb.log.warning('%s: latch check skipped (no hardware input)', name)
        return
    mask = field_mask(bf)
    if bf.access == 'roll':
        active, opposite = mask, 0
    else:
        active, opposite = 0, mask
    await _drive_input(bench, reg, bf, opposite)
    expect(await _read_field(bench, reg, bf) == opposite,
           '%s latch value mismatch' % name)
    if 'e' not in bf.hardware:
        # A continuous hardware input can clear the latch again before the
        # next read, so the read that latches the active value may need to be
        # followed by another one.
        await _drive_input(bench, reg, bf, active)
    value = None
    for _ in range(2):
        value = await _read_field(bench, reg, bf)
        if value == active:
            break
    expect(value == active, '%s latched value was not restored' % name)


async def check_bitfield(bench, reg, bf):
    """Run generic checks for one bit field."""
    name = '%s.%s' % (reg.name, bf.name)
    if 'q' in bf.hardware:
        if bf.access == 'rw':
            await _check_rw_queue(bench, reg, bf)
        elif bf.access == 'ro':
            await _check_ro_queue(bench, reg, bf)
        elif bf.access == 'wo':
            await _check_wo_queue(bench, reg, bf)
        else:
            cocotb.log.warning('%s: queue check skipped', name)
        return

    if bf.access not in ('roll', 'rolh', 'roc'):
        if bf.access in ('wo', 'wosc'):
            expect(await _read_field(bench, reg, bf) == 0,
                   '%s reset read did not return zero' % name)
        elif 'i' in bf.hardware and 'e' not in bf.hardware:
            pass
        else:
            expect(await _read_field(bench, reg, bf) == bf.reset,
                   '%s reset mismatch' % name)

    if bf.access in ('rw', 'rw1t'):
        await _check_rw(bench, reg, bf)
    elif bf.access == 'rw1c':
        await _check_rw1c(bench, reg, bf)
    elif bf.access == 'rw1s':
        await _check_rw1s(bench, reg, bf)
    elif bf.access in ('ro', 'roc'):
        await _check_ro(bench, reg, bf)
    elif bf.access in ('wo', 'wosc'):
        await _check_wo(bench, reg, bf)
    elif bf.access in ('roll', 'rolh'):
        await _check_latch(bench, reg, bf)
    else:
        cocotb.log.warning('%s: unsupported access mode %s', name, bf.access)


async def check_register(bench, reg_name):
    """Run generic checks for one register by name."""
    reg = bench.rmap[reg_name]
    cocotb.log.info('Checking register %s', reg.name)
    q_fields = [bf for bf in reg if 'q' in bf.hardware]
    if len(q_fields) > 1:
        cocotb.log.warning('%s: multiple queue fields are not supported, '
                           'register skipped', reg.name)
        return
    read_queue = _has_read_queue(reg)
    for bf in reg:
        if read_queue and not ('q' in bf.hardware and 'r' in bf.access):
            cocotb.log.warning('%s.%s: skipped because the register has a '
                               'read queue field', reg.name, bf.name)
            continue
        await check_bitfield(bench, reg, bf)


async def check_all_registers(bench):
    """Run generic checks for every register in the map."""
    for reg in bench.rmap:
        await check_register(bench, reg.name)
