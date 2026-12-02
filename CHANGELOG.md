## Unreleased

* Added the `CocotbBench` generator and the default `[regs_tb]` target: it emits a cocotb testbench with one test per register for the generated Local Bus, APB, AXI-Lite or Avalon-MM register map
* Moved the reusable cocotb BFMs, reset/clock handling and register checks to `marauder_register.cocotb_bench`; the repository HDL tests now use the same package module
* HDL bench tests (`tests/hdl`) now use [cocotb](https://www.cocotb.org/) instead of SystemVerilog testbenches driven by ModelSim/Vivado
* Python bus functional models cover the Local Bus, APB, AXI-Lite and Avalon-MM interfaces for both Verilog and VHDL register maps
* Added cocotb bench tests for the generated APB, AXI-Lite and Avalon-MM to Local Bus bridges
* Validation now runs with GHDL and NVC for VHDL; the CI no longer installs ModelSim
* Fixed VHDL generation for the `lb` interface: `wready`/`rvalid` output ports were read internally, which is illegal in VHDL-93

## 1.1.0 (2026-12-01)

**First release of the Marauder fork.**

The fork of [Corsair](https://github.com/esynr3z/corsair) takes over the maintenance of the frozen 1.x line and is renamed:

* Distribution and package renamed from `marauder` to `marauder-register` / `marauder_register`: install with `pip install marauder-register`, import with `import marauder_register`. The plain `marauder` name on PyPI is taken by an unrelated Unreal Engine tool, hence the suffix; the CLI command stays `marauder`.
* There are no compatibility shims - all references have to be renamed once
* Modernized packaging: `pyproject.toml` replaces `setup.py`, version is self-contained (`marauder/_version.py`, no GitPython at build time), minimum Python is 3.8
* Publish workflow rebuilt on `python -m build` with `twine check` and PyPI upload via the official GitHub action

**Breaking changes in the Python API. The command line workflow (`csrconfig` based) is unchanged except for the executable name, only the library API is affected.**

* Validation errors now raise `MarauderError` (subclass of `ValueError`) instead of `AssertionError`, so they can no longer be stripped by running Python with `-O`
* Removed the module level global configuration singleton (`corsair.config.globcfg` and `corsair.config.set_globcfg`):
    * `RegisterMap` now accepts a `globcfg` dictionary as a constructor argument and owns its copy of the configuration (`RegisterMap(globcfg)`), missing keys fall back to defaults, wrong values fail with `MarauderError`
    * Generators accept an explicit `globcfg` kwarg; if not provided, they fall back to `RegisterMap.globcfg` of the passed register map, or to default values
    * Register, bit field and enum objects get their configuration bound automatically when added to a register map, so name case forcing is no longer affected by later global config changes
* Interface data width checks of bit fields moved from `Register` to `RegisterMap` (data width is a property of a register map interface, not of a standalone register)
* All file I/O is done with explicit UTF-8 encoding, fixed leaked file handles in config module
* Fixed a wrong variable in the `register_reset` validation error message
* Fixed a global mutation of `yaml.Dumper` by the YAML generator (a local dumper class is used instead)
* Fixed `Generator.make_target()` method mutating the object it is called on
* Fixed wrong column check in `ReadTxt` generator that was silently dropping reset values
* Unknown options in the `[globcfg]` section of a `csrconfig` file and in `RegisterMap(globcfg)` are rejected with a clear error (typo protection)
* Duplicate-name checks are now aware of case forcing even for objects not yet added to a register map (names that would collide after `force_name_case` binding are rejected at insertion)
* Fixed a wrong variable in the Verilog header template: bit field `*_MASK` defines were generated from the register address instead of the field mask
* CLI reports wrong arguments of custom generators as a friendly error instead of a traceback

## 1.0.4 (2023-03-17)

* Fix rolh/roll missing latch bug
* Fix constants comparison on address in vhdl
* Fix C/C++ header generation

## 1.0.3 (2023-03-06)

* Various bug fixes

## 1.0.2 (2021-09-26)

* Fix overlapping of bitfiled names in rendered images for registers

## 1.0.1 (2021-09-08)

* Fix an issue where the input globconfig file was not being applied to generators

## 1.0.0 (2021-09-03)

**Reworking the entire project almost from scratch. Lots of breaking changes.**

* New configuration file format (INI)
* New file generation flow (more clear)
* Do refactoring of all core modules
* Add enums
* Add C header generator
* Add Verilog header generator
* Add SystemVerilog package generator
* Embed bus interface (AXI-Lite, APB, Avalon-MM) into a register map
* Add VHDL register map generator
* Add plenty of examples
* Rework of documentation
* Update the tests
* Many minor tweaks and fixes


## 0.3.0 (2021-02-21)

* Fix Markdown table row endings.
* Add 'Reserved' bitfields to Markdown.
* Fix installation guides.
* Implement access_strobes attribute for register.
* Implement complementary registers.
* Implement write_lock attribute for register.
* Implement FIFO bitfield modifier.
* Implement AXI-Lite to Local Bus bridge on Verilog.
* Implement Avalon-MM to Local Bus bridge on Verilog.

## 0.2.0 (2021-01-08)

* Rework CLI keys
* Fix entry point for CLI
* Add Verilog and Markdown writers for a register map
* Add Local Bus bridge writer
* Implement APB to Local Bus bridge on Verilog
* Setup HDL testing environment
* Setup CI/CD via Github Actions
* Documentation fixes, code prettifying and etc.

## 0.1.0 (2020-12-16)

* Setup repository
* Setup documentation
* Setup testing
* Implementation of core classes
* Add support of running from a command line
* Add JSON and YAML readers
* Add JSON and YAML writers
