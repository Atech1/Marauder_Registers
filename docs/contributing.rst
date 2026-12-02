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

Install PyTest:

::

    python3 -m pip install -U pytest pytest-xdist

HDL tests use Modelsim, so make sure that Modelsim is installed and visible in PATH.


Run tests from the root folder on all available cores:

::

    pytest -v -n auto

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
