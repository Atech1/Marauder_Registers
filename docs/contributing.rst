=================
Developer's guide
=================

Installation
============

.. note::
    Depending on your system, Python executable might be ``python`` or ``python3``.
    If there any permissions issues, add ``--user`` key to the installation scripts.

Clone the Marauder repository and install the package in editable mode with all
runtime dependencies (declared in ``pyproject.toml``):

::

    git clone <repository URL>
    cd Marauder
    python3 -m pip install -e .

Check that everything is working:

::

    python3 -m marauder_register --help


Code style
==========

`PEP 8 Speaks <https://github.com/OrkoHunter/pep8speaks/>`_ is added to automatically review Python code style over Pull Requests.

Linter settings:

* Linter: pycodestyle
* Max line length: 120
* Errors and warnings to ignore: W504, E402, E731, C406, E741

You can also install `PEP8 Git Commit Hook <https://gist.github.com/esynr3z/206e164023a794eb0c96d827de31bd49>`_ and code style will be checked before any commit.

Testing
=======

Install PyTest and the cocotb test runner:

::

    python3 -m pip install -U pytest pytest-xdist cocotb

The HDL bench tests in ``tests/hdl`` are written with `cocotb <https://www.cocotb.org/>`_
and need an HDL simulator. VHDL is currently tested with GHDL and NVC:

::

    # Debian/Ubuntu
    sudo apt-get install -y ghdl

NVC is also supported and is the default VHDL simulator on Windows; install
it from your package manager or from https://github.com/nickg/nvc/releases.

Verilog tests use Icarus Verilog and are skipped when ``iverilog`` is not in
``PATH``. They are not part of the current validation flow.

Run tests from the root folder on all available cores. Select the simulator
with the ``SIM`` environment variable:

::

    SIM=ghdl pytest -v -n auto
    SIM=nvc pytest -v -n auto

Without ``SIM``, VHDL uses GHDL on Linux/macOS and NVC on Windows, while
Verilog uses Icarus Verilog. The cocotb test modules are in
``tests/hdl/cocotb``; VHDL register-map tests cover the APB, AXI-Lite,
Avalon-MM and Local Bus interfaces, and bridge tests cover the APB, AXI-Lite
and Avalon-MM to Local Bus bridges.

Run tests for docstrings:

::

    pytest --doctest-modules marauder_register

Documentation
=============

Install Sphinx and extensions:

::

    python3 -m pip install -r docs/requirements.txt

Run from ``docs`` folder to build the documentation:

::

    make clean html
