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

    Marauder-register --help

Code style
==========

Python code style is checked with `Ruff <https://docs.astral.sh/ruff/>`_ in CI.
The configuration is in ``pyproject.toml``: line length 120, Python 3.8
target, and the ``E4``/``E7``/``E9``/``F`` rules plus ``E501``.

Install Ruff (it is also part of the test extras) and run it before
committing:

::

    python3 -m pip install -U ruff
    ruff check .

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

Publishing
==========

Releases are published to PyPI by ``.github/workflows/publish-on-release.yml``
when a ``v*`` tag is pushed. The workflow uses PyPI Trusted Publishing, so no
API token secret is required. Configure a trusted publisher on PyPI for:

* owner: ``Atech1``
* repository: ``Marauder_Registers``
* workflow: ``publish-on-release.yml``

Make sure the version in ``marauder_register/_version.py`` matches the tag
before pushing it.

TestPyPI uses a separate trusted publisher for
``.github/workflows/publish-testpypi.yml``. To dry-run a release, run the
**Publish to TestPyPI** workflow manually from GitHub Actions. TestPyPI does
not allow reusing a version, so use a dev or release-candidate version if the
current version was already uploaded.

If the trusted publisher was configured with a GitHub environment, add the
matching ``environment:`` entry to the job (for example ``pypi`` or
``testpypi``). The current workflows assume no environment.

Install a TestPyPI build with:

::

    python3 -m pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple marauder-register

Check that the installed executable reports the expected version:

::

    Marauder-register --version

Documentation
=============

Install Sphinx and extensions:

::

    python3 -m pip install -r docs/requirements.txt

Run from ``docs`` folder to build the documentation:

::

    make clean html
