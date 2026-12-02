#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""cocotb bench infrastructure for Marauder HDL tests.

Contains clock/reset handling, register-map helpers and Python bus functional
models (BFMs) for Local Bus, APB, AXI-Lite and Avalon-MM.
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
        strb = (1 << (len(self.dut.wstrb))) - 1 if strb is None else strb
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
        strb = (1 << (len(self.dut.pstrb))) - 1 if strb is None else strb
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
        strb = (1 << (len(self.dut.axil_wstrb))) - 1 if strb is None else strb
        # Address write channel
        await self.clk.falling()
        self.dut.axil_awaddr.value = addr
        self.dut.axil_awprot.value = 0
        self.dut.axil_awvalid.value = 1
        await self._handshake(self.dut.axil_awvalid, self.dut.axil_awready)
        await self.clk.falling()
        self.dut.axil_awvalid.value = 0
        self.dut.axil_awaddr.value = 0
        # Data write channel
        self.dut.axil_wdata.value = data
        self.dut.axil_wstrb.value = strb
        self.dut.axil_wvalid.value = 1
        await self._handshake(self.dut.axil_wvalid, self.dut.axil_wready)
        await self.clk.falling()
        self.dut.axil_wvalid.value = 0
        self.dut.axil_wdata.value = 0
        self.dut.axil_wstrb.value = 0
        # Write response channel
        self.dut.axil_bready.value = 1
        await self._handshake(self.dut.axil_bvalid, self.dut.axil_bready)
        await self.clk.falling()
        self.dut.axil_bready.value = 0

    async def read(self, addr):
        # Address read channel
        await self.clk.falling()
        self.dut.axil_araddr.value = addr
        self.dut.axil_arprot.value = 0
        self.dut.axil_arvalid.value = 1
        await self._handshake(self.dut.axil_arvalid, self.dut.axil_arready)
        await self.clk.falling()
        self.dut.axil_arvalid.value = 0
        self.dut.axil_araddr.value = 0
        # Read data channel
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
        strb = (1 << (len(self.dut.byteenable))) - 1 if strb is None else strb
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
    """Register-map test bench: clock, reset, bus master and hardware ports."""

    _clock_started = False

    def __init__(self, dut, interface, reset, rmap=None):
        self.dut = dut
        self.interface = interface
        self.reset = reset
        self.reset_active = 1 if 'pos' in reset else 0
        self.rmap = rmap
        self.clk = SignalClock(dut.clk)
        self.master = MASTERS[interface](dut, self.clk)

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
        # Defaults used by the original SystemVerilog testbench
        reg = self.rmap['REGROLX']
        if self.has_sig(reg, reg['BFLL'], 'in'):
            self.sig(reg, reg['BFLL'], 'in').value = 1
        if self.has_sig(reg, reg['BFLLE'], 'in'):
            self.sig(reg, reg['BFLLE'], 'in').value = 1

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
        """Start the clock once and reset the DUT."""
        if not Bench._clock_started:
            self.driver = Clock(self.dut.clk, CLOCK_PERIOD_NS, unit='ns')
            self.driver.start()
            Bench._clock_started = True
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
            # Sample in the middle of the cycle, before the handshake edge.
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
        # Wait for the bridge to assert ren (sample mid-cycle).
        while True:
            await self.clk.falling()
            await Timer(1, unit='ps')
            if sig_int(self.dut.ren):
                break
        for _ in range(waitstates):
            await self.clk.rising()
        # Drive the response on the falling edge so it is stable for the next
        # rising edge (the actual Local Bus handshake).
        await self.clk.falling()
        self.dut.rdata.value = value
        self.dut.rvalid.value = 1
        await self.clk.rising()
        await self.clk.falling()
        self.dut.rdata.value = 0
        self.dut.rvalid.value = 0
        await self.clk.rising()
        await Timer(1, unit='ps')
        assert sig_int(self.dut.ren) == 0, 'Local Bus ren was not deasserted'


class BridgeBench:
    """Bridge test bench: clock, reset and a Local Bus slave."""

    _clock_started = False

    def __init__(self, dut, bridge, reset):
        self.dut = dut
        self.bridge = bridge
        self.reset = reset
        self.has_reset = hasattr(dut, 'rst')
        self.has_clock = hasattr(dut, 'clk')
        self.reset_active = 1 if 'pos' in reset else 0
        if self.has_clock:
            self.clk = SignalClock(dut.clk)
        else:
            self.clk = VirtualClock()
        self.master = MASTERS[bridge](dut, self.clk)
        self.slave = LbSlave(dut, self.clk)
        self.driver = None

    async def start(self):
        if self.has_clock and not BridgeBench._clock_started:
            self.driver = Clock(self.dut.clk, CLOCK_PERIOD_NS, unit='ns')
            self.driver.start()
            BridgeBench._clock_started = True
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
