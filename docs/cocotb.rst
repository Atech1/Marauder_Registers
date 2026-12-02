.. _cocotb:

=====================
Generated testbenches
=====================

Marauder can generate a `cocotb <https://www.cocotb.org/>`_ testbench for the
register map. The ``CocotbBench`` generator emits a normal Python test module
with one cocotb test case per register. The tests use the register map
metadata to drive the generated bus interface and check the register
behaviour.

Configuration
=============

Add a ``CocotbBench`` target to ``csrconfig``. The ``interface`` parameter
must match the interface used by the HDL target:

.. code-block:: ini

    [vhdl_module]
    path = hw/regs.vhd
    interface = apb
    generator = Vhdl

    [regs_tb]
    path = tb/regs_tb.py
    interface = apb
    generator = CocotbBench

The generated testbench uses the global ``data_width``, ``address_width`` and
``register_reset`` settings. Generate the HDL and the testbench from the same
``csrconfig`` so that the two stay in sync.

The templates created by ``Marauder-register -t`` already include a ``[regs_tb]``
section using ``interface = axil``. Change it if your HDL target uses another
interface.

Running the testbench
=====================

The generated module requires ``cocotb`` and ``marauder-register``. It is a
normal cocotb module, so it can be run with a cocotb Makefile or the
``cocotb_tools.runner`` API.

For example, for a VHDL register map and GHDL:

.. code-block:: make

    SIM ?= ghdl
    TOPLEVEL_LANG ?= vhdl
    VHDL_SOURCES += $(PWD)/../hw/regs.vhd
    TOPLEVEL = regs
    MODULE = regs_tb
    include $(shell cocotb-config --makefiles)/Makefile.sim

For a Verilog register map with Icarus Verilog:

.. code-block:: make

    SIM ?= icarus
    TOPLEVEL_LANG ?= verilog
    VERILOG_SOURCES += $(PWD)/../hw/regs.v
    TOPLEVEL = regs
    MODULE = regs_tb
    include $(shell cocotb-config --makefiles)/Makefile.sim

Run the Makefile from the directory containing the generated test module (or
make sure that directory is in ``PYTHONPATH``). ``SIM`` can be set to any
cocotb-supported simulator, for example ``ghdl``, ``nvc``, ``icarus`` or
``verilator``.

What is checked
===============

For every register, the generated testbench checks the bits that can be
verified from the register map description:

* reset values
* ``rw`` and ``rw1t`` write/readback, hardware output values and hardware
  input/enable paths
* hardware ``set``, ``clear`` and ``lock`` behaviour on ``rw`` fields
* ``rw1c`` and ``rw1s`` access semantics
* ``ro``, ``roc``, fixed (``f``) and hardware-input fields
* ``wo`` and ``wosc`` write-only behaviour
* queue (``q``) fields, including write and read FIFOs
* basic ``roll``/``rolh`` latch behaviour

The generated tests are a useful regression baseline, not a replacement for
directed verification of a specific design. Checks that cannot be automated
reliably are reported as warnings in the cocotb log and are skipped.

Generated file
==============

The output is an ordinary Python module. It contains:

* a ``make_rmap()`` function that recreates the register map metadata
* one ``@cocotb.test()`` function per register, named ``test_<register>``

The generated file can be extended with project-specific tests. If it is
regenerated, those edits will be overwritten, so keep custom tests in a
separate module or use a custom generator.

Limitations
===========

* A register with more than one queue (``q``) field is skipped.
* For a read-on-clear (``roc``) field with a continuous hardware input
  (``i`` without ``e``), the read value is checked but the clear phase is not.
* For an ``rw`` field with a continuous hardware input (``i`` without ``e``),
  the input path is checked; the write check is skipped because the input
  immediately overrides the written value.
* Advanced simultaneous read/latch timing for ``roll`` and ``rolh`` fields is
  not generated; only the basic latch behaviour is checked.
* The generated tests are a smoke/regression suite, not an exhaustive
  verification suite.

.. note::

    VHDL generation of multi-bit ``roll``/``rolh`` fields currently has a
    known issue. See the :doc:`changelog` for details and
    workarounds.

See also
========

Check the :ref:`Generators API <generators-api>` page for the generator
parameters and the ``marauder_register.cocotb_bench`` module for the reusable
bench helpers.
