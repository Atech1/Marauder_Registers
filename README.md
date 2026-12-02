# Marauder

> ### 🏴‍☠️ This is Marauder — a maintained fork of Corsair
>
> The [original Corsair project](https://github.com/esynr3z/corsair) has been **archived on GitHub**, and upstream froze the 1.x line (see the [release 2.x roadmap](https://github.com/esynr3z/corsair/discussions/97)). The planned 2.x rewrite **stalled on the archived `dev2` branch and never reached PyPI** — `1.0.4` is still the newest installable Corsair, so the 1.x line is where the working tool lives.
>
> I like this tool far too much to let it stagnate, so I've forked it as **Marauder**, which **continues the 1.x line**. The goal is straightforward: **keep Corsair alive and moving** — take on support for existing users, fix bugs, and add new features and generators. If Corsair was part of your flow, Marauder is intended to be a drop-in continuation of it.
>
> Bug reports, feature requests and pull requests are all welcome here. Huge thanks to [@esynr3z](https://github.com/esynr3z) for building Corsair in the first place — Marauder exists entirely on that foundation, and the original MIT license and attribution are retained.

![marauder_logo](https://raw.githubusercontent.com/Atech1/Marauder_Registers/master/docs/img/logo.png)

[![tests](https://img.shields.io/github/actions/workflow/status/Atech1/Marauder_Registers/test-on-push.yml?label=tests&branch=master)](https://github.com/Atech1/Marauder_Registers/actions/workflows/test-on-push.yml)
[![published](https://img.shields.io/pypi/v/marauder-register?label=published)](https://pypi.org/project/marauder-register/)

Marauder is a tool that makes it easy to create and maintain control and status register (CSR) map for any HDL project. It allows you to describe your register map in a single file and then generate HDL code, headers, documentation and other things. This effectively eliminates any mismatches between hardware, software and documentation of your IP-core.

![marauder_flow](https://raw.githubusercontent.com/Atech1/Marauder_Registers/master/docs/img/marauder_flow.png)

## Features

- Various human-readable input formats: JSON, YAML or plain text table
- HDL code generation: Verilog or VHDL module with register map, Verilog header or SystemVerilog package with parameters and definitions
- Multi-protocol support: APB, AXI-Lite, Avalon-MM
- Documentation generation: Markdown, AsciiDoc
- Generation of software-related files: C header, Python module
- Extensibility: support of external file generators
- API: creation of custom workflow with Marauder API
- Verification: generated cocotb testbench with per-register tests

The documentation is in the [docs](https://github.com/Atech1/Marauder_Registers/blob/master/docs/index.rst) directory of this repository (Sphinx sources).

## Install

Depending on your system, Python 3 executable might be `python` or `python3`.
If there any permissions issues, add `--user` key to the installation scripts.

To install the latest stable release:

```sh
python3 -m pip install -U marauder-register
```

## Quick start

The best way to start is to create templates. You can create one for a register map in a format you like (choose onе from `json`, `yaml`, `txt`) :

```sh
Marauder-register -t yaml
```

This generates two files: one for register map in the format specified `regs.yaml`, and other for configuration - `csrconfig`.

Register map consists of a collection of memory mapped registers (also referred as CSRs), and registers are made up of bit fields. For example, register map of one register looks like this in YAML:

```yaml
regmap:
-   name: CTRL
    description: Control register
    address: 8
    bitfields:
    -   name: BAUD
        description: Baudrate value
        reset: 0
        width: 2
        lsb: 0
        access: rw
        hardware: o
        enums:
        -   name: B9600
            description: 9600 baud
            value: 0
        -   name: B38400
            description: 38400 baud
            value: 1
        -   name: B115200
            description: 115200 baud
            value: 2
```

To know more about registers, bit fields and their attributes please check the [Register map](https://github.com/Atech1/Marauder_Registers/blob/master/docs/regmap.rst) documentation page.

Marauder is configuration-file-oriented tool. By default, it uses INI configuration file `csrconfig`. It specifies all the things needed for generation - input register map file, global parameters and output files (also called targets). It may looks like this:

```ini
[globcfg]
data_width = 32
address_width = 16
register_reset = sync_pos

[v_module]
path = regs.v
interface = axil
generator = Verilog

[c_header]
path = regs.h
generator = CHeader
```

Check the [Configuration file](https://github.com/Atech1/Marauder_Registers/blob/master/docs/config.rst) page to get more details about `csrconfig` and the [Introduction](https://github.com/Atech1/Marauder_Registers/blob/master/docs/introduction.rst) page to get general information about workflow.

`csrconfig` also acts like a build script for Marauder, so just run in the directory with `csrconfig` file:

```sh
Marauder-register
```

And then all the magic happens.

There are some additional options for overriding working directory, register map or configuration file - to get help simply run

```sh
Marauder-register -h
```

If you looking for some more examples please check `examples` folder.

## Testbench generation

Marauder can also generate a cocotb testbench for the register map. Add a
`CocotbBench` target to `csrconfig`:

```ini
[regs_tb]
path = tb/regs_tb.py
interface = axil
generator = CocotbBench
```

Then run `Marauder-register` as usual. The generated module contains one cocotb test
per register and can be run with the cocotb runner or a cocotb Makefile.
See the [Generated testbenches](https://github.com/Atech1/Marauder_Registers/blob/master/docs/cocotb.rst) documentation for the full
workflow and limitations.

## Development

Please follow the [Developer's Guide](https://github.com/Atech1/Marauder_Registers/blob/master/docs/contributing.rst).

### HDL bench tests (cocotb)

The HDL benches in `tests/hdl` run under [cocotb](https://www.cocotb.org/).
Install the test extras and a VHDL simulator:

```sh
python3 -m pip install -e ".[test]"

# Debian/Ubuntu
sudo apt-get install -y ghdl
```

NVC is also supported and is the default VHDL simulator on Windows. See the
[NVC releases](https://github.com/nickg/nvc/releases) if it is not available
from your package manager.

Run the VHDL benches with GHDL or NVC:

```sh
SIM=ghdl pytest -v tests/hdl -k vhdl
SIM=nvc  pytest -v tests/hdl -k vhdl
```

Without `SIM`, VHDL uses GHDL on Linux/macOS and NVC on Windows. Add
`-n auto` to run the matrix in parallel, or narrow it with pytest keywords.
For example, to run only the APB register-map tests:

```sh
SIM=ghdl pytest -v tests/hdl -k "vhdl and apb and test_rmap"
```

The matrix covers the Local Bus, APB, AXI-Lite and Avalon-MM register-map
interfaces, the APB/AXI-Lite/Avalon-MM to Local Bus bridges, and all four
reset styles. The cocotb test modules live in `tests/hdl/cocotb`; the pytest
wrappers generate the RTL and invoke the cocotb runner.

Verilog benches require Icarus Verilog (`iverilog`) and are skipped
automatically when it is not installed. Current validation is done with
GHDL and NVC for VHDL.

## License

Marauder is licensed under [MIT License](https://github.com/Atech1/Marauder_Registers/blob/master/LICENSE.txt).

Corsair, the tool Marauder is forked from, was created by [@esynr3z](https://github.com/esynr3z) and is licensed under the MIT license as well.
