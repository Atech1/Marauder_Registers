#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Register map
"""

from . import utils
from . import config
from .exceptions import MarauderError
from .reg import Register
from .bitfield import BitField
from .enum import EnumValue
import json
import yaml


class RegisterMap():
    """CSR map

    :param globcfg: dictionary with global configuration (see :func:`marauder_register.config.default_globcfg`).
        Missing keys fall back to default values, unknown keys are rejected. If not provided,
        a default configuration is used.
    """

    def __init__(self, globcfg=None):
        self._regs = []
        # assignment goes through the 'globcfg' property setter with validation
        self.globcfg = globcfg

    @property
    def globcfg(self):
        """Dictionary with the global configuration of the register map."""
        return self._globcfg

    @globcfg.setter
    def globcfg(self, globcfg):
        cfg = config.default_globcfg()
        if globcfg is not None:
            cfg.update(globcfg)
        config.validate_globcfg(cfg)
        self._globcfg = cfg
        # re-bind a new configuration to all objects inside the register map
        for reg in getattr(self, '_regs', []):
            reg.set_globcfg(cfg)

    def __eq__(self, other):
        if self.__class__ != other.__class__:
            raise TypeError("Failed to compare '%s' with '%s'!" % (repr(self), repr(other)))
        else:
            return self.as_dict() == other.as_dict()

    def __ne__(self, other):
        if self.__class__ != other.__class__:
            raise TypeError("Failed to compare '%s' with '%s'!" % (repr(self), repr(other)))
        else:
            return not self.__eq__(other)

    def __repr__(self):
        return 'RegisterMap()'

    def __str__(self):
        return self.as_str()

    def as_str(self, indent=''):
        """Create indented string with the information about register map."""
        inner_indent = indent + '  '
        regs = [reg.as_str(inner_indent) for reg in self.regs]
        regs_str = '\n'.join(regs) if regs else inner_indent + 'empty'
        return indent + 'register map:\n' + regs_str

    def as_dict(self):
        """Return register map as a dictionary."""
        return {reg.name: reg.as_dict() for reg in self.regs}

    def __len__(self):
        """Calculate number of the registers"""
        return len(self._regs)

    def __iter__(self):
        """Create iterator over registers"""
        return iter(self._regs)

    def __getitem__(self, key):
        """Get register by name or index"""
        try:
            if isinstance(key, str):
                return next(reg for reg in self if reg.name == key)
            else:
                return self._regs[key]
        except (StopIteration, TypeError, KeyError, IndexError):
            raise KeyError("There is no register with a name/index '%s'!" % (key))

    def __setitem__(self, key, value):
        """Set register by key"""
        raise KeyError("Not able to set '%s' register directly!"
                       " Try use add_registers() method." % (key))

    @property
    def reg_names(self):
        """List with all register names."""
        return [reg.name for reg in self]

    def _addr_resolve(self, reg):
        """Resolve address for a register with no address.

        :raises MarauderError: if an address can't be resolved
        """
        # some error checks
        if len(self) == 0:
            raise MarauderError("Register '%s' with no address is not allowed to be the first register in a map!" %
                               (reg.name))
        if self.globcfg['address_increment'] == 'none':
            raise MarauderError(
                "Register '%s' with no address is not allowed when address auto increment is disabled!" %
                (reg.name))

        prev_addr = self.regs[-1].address

        if self.globcfg['address_increment'] == 'data_width':
            addr_step = self.globcfg['data_width'] // 8
        else:
            addr_step = self.globcfg['address_increment']

        reg.address = prev_addr + addr_step

    def _addr_check_alignment(self, reg):
        """Check address alignment.

        :raises MarauderError: if an address is not aligned
        """
        if self.globcfg['address_alignment'] == 'none':
            align_val = 1
        elif self.globcfg['address_alignment'] == 'data_width':
            align_val = self.globcfg['data_width'] // 8
        else:
            align_val = self.globcfg['address_alignment']

        if (reg.address % align_val) != 0:
            raise MarauderError("Register '%s' with address '%d' is not %d bytes alligned!" %
                               (reg.name, reg.address, align_val))

    def _addr_check_conflicts(self, reg):
        """Check address conflicts with other registers.

        :raises MarauderError: if an address conflicts
        """
        for r in self._regs:
            if r is reg:
                # a register is not conflicting with itself (the case during full map validation)
                continue
            if r.address == reg.address:
                raise MarauderError(
                    "Register '%s' with address '%d' conflicts with register '%s' with the same address!" %
                    (reg.name, reg.address, r.name))

    def _check_dwidth(self, reg):
        """Check that bit fields of a register fit into interface data width.

        :raises MarauderError: if a bit field exceeds data width
        """
        data_width = self.globcfg['data_width']
        for bf in reg.bitfields:
            if bf.msb >= data_width:
                raise MarauderError("Field '%s' (msb=%d) of register '%s' exceeds interface data width %d!" %
                                   (bf.name, bf.msb, reg.name, data_width))

    @property
    def regs(self):
        """List with register objects."""
        return self._regs

    def add_registers(self, new_regs):
        """Add list of registers.

        Register are automatically sorted and stored in the ascending order of addresses.

        :raises MarauderError: if a register conflicts with registers already present in the map
        """
        # hack to handle single elements
        new_regs = utils.listify(new_regs)

        # add register one by one
        for reg in new_regs:
            # bind a global configuration to the register and all objects inside it
            reg.set_globcfg(self.globcfg)
            # check name uniqueness
            reg_names = [utils.cmp_name(name, self.globcfg)
                         for name in self.reg_names]
            if utils.cmp_name(reg.name, self.globcfg) in reg_names:
                raise MarauderError("Register with name '%s' is already present!" % (reg.name))
            # check bit fields vs interface data width, same rules as in validate()
            self._check_dwidth(reg)
            # apply calculated address if register address is empty
            if reg.address is None:
                self._addr_resolve(reg)
            # check address alignment, same rules as in validate()
            self._addr_check_alignment(reg)
            # check address conflicts, same rules as in validate()
            self._addr_check_conflicts(reg)
            # if we here - all is ok and register can be added
            try:
                # find position to insert register and not to break ascending order of addresses
                reg_idx = next(i for i, r in enumerate(self._regs) if r.address > reg.address)
                self._regs.insert(reg_idx, reg)
            except StopIteration:
                # when registers list is empty or all addresses are less than the current one
                self._regs.append(reg)
        return self

    def validate(self):
        """Validate the register map.

        :raises MarauderError: on any problem with register map contents or its configuration
        """
        cmp_names = [utils.cmp_name(name, self.globcfg) for name in self.reg_names]
        for reg in self.regs:
            if cmp_names.count(utils.cmp_name(reg.name, self.globcfg)) != 1:
                raise MarauderError("Register '%s' name is not unique!" % (reg.name))
            # re-check map level rules, same helpers as in add_registers()
            self._check_dwidth(reg)
            if reg.address is not None:
                self._addr_check_alignment(reg)
                self._addr_check_conflicts(reg)
            reg.validate()

    def read_file(self, path):
        """Read register map from file (based on extension).

        :raises MarauderError: on any problem with file parsing
        """
        ext = utils.get_file_ext(path)
        if ext in ['.yaml', '.yml']:
            self.read_yaml(path)
        elif ext == '.json':
            self.read_json(path)
        elif ext == '.txt':
            self.read_txt(path)
        else:
            raise MarauderError("Unknown extension '%s' of the file '%s'" % (ext, path))

    def _get_regmap_data(self, data, path):
        """Extract a 'regmap' section from a parsed file data."""
        try:
            return data['regmap']
        except (KeyError, TypeError):
            raise MarauderError("File '%s' doesn't contain a 'regmap' key with register map data!" % path)

    def read_json(self, path):
        """Read register map from JSON file.

        :raises MarauderError: on any problem with file parsing
        """
        with open(path, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
            except UnicodeDecodeError as e:
                raise MarauderError("Register map file '%s' is not a valid UTF-8 text file: %s" % (path, e))
            except json.JSONDecodeError as e:
                raise MarauderError("Can't parse register map JSON file '%s': %s" % (path, e))
            self._fill_from_file_data(self._get_regmap_data(data, path), path)

    def read_yaml(self, path):
        """Read register map from YAML file.

        :raises MarauderError: on any problem with file parsing
        """
        with open(path, 'r', encoding='utf-8') as f:
            try:
                data = yaml.safe_load(f)
            except UnicodeDecodeError as e:
                raise MarauderError("Register map file '%s' is not a valid UTF-8 text file: %s" % (path, e))
            except yaml.YAMLError as e:
                raise MarauderError("Can't parse register map YAML file '%s': %s" % (path, e))
            self._fill_from_file_data(self._get_regmap_data(data, path), path)

    def read_txt(self, path):
        """Read register map from text file.

        :raises MarauderError: on any problem with file parsing
        """
        with open(path, 'r', encoding='utf-8') as f:
            try:
                raw_lines = f.readlines()
            except UnicodeDecodeError as e:
                raise MarauderError("Register map file '%s' is not a valid UTF-8 text file: %s" % (path, e))
        data = []
        reg_start_idx = None
        for i, line in enumerate(raw_lines):
            if '-----' in line:
                reg_start_idx = i + 1
            if reg_start_idx and i >= reg_start_idx:
                # register with one bitfield template
                reg = {"name": None, "description": None,
                       "bitfields": [{"width": None, "access": None, "hardware": None}]}
                # prepare the line
                line_data = [s.strip() for s in line.split("|")[1:-1]]
                if len(line_data) != 7:
                    raise MarauderError("Not enough / too much columns in line %d. Plese fix!" % (i + 1))
                # extract register properties
                reg["address"] = line_data[0] if line_data[0] else None
                reg["name"] = line_data[1]
                reg["bitfields"][0]["width"] = line_data[2]
                reg["bitfields"][0]["access"] = line_data[3]
                reg["bitfields"][0]["hardware"] = line_data[4]
                if line_data[5]:  # reset value can be ommited
                    reg["bitfields"][0]["reset"] = line_data[5]
                reg["description"] = line_data[6]
                data.append(reg)
        if not reg_start_idx:
            raise MarauderError("Can't find table with registers!")
        try:
            self._fill_from_file_data(data, path)
        except MarauderError:
            raise
        except (ValueError, TypeError) as e:
            raise MarauderError("Can't read register map from file '%s': %s" % (path, e))

    def _fill_from_file_data(self, data, path=None):
        """Fill register map with data from file.

        :raises MarauderError: on any problem with file data structure or contents
        """
        if not isinstance(data, list):
            raise MarauderError("Register map in file '%s' must be a list of registers!" % path)
        self._regs = []
        for data_reg in data:
            if not isinstance(data_reg, dict):
                raise MarauderError("Register in file '%s' must be a dictionary, but '%s' provided!" %
                                   (path, type(data_reg)))
            if 'bitfields' not in data_reg.keys():
                raise MarauderError("Missing 'bitfields' in the register entry '%s' of the file '%s'!" %
                                   (data_reg.get('name'), path))
            if not isinstance(data_reg['bitfields'], list):
                raise MarauderError("'bitfields' of the register '%s' in file '%s' must be a list of bitfields!" %
                                   (data_reg.get('name'), path))
            for data_bf in data_reg['bitfields']:
                if not isinstance(data_bf, dict):
                    raise MarauderError("Bitfield in file '%s' must be a dictionary, but '%s' provided!" %
                                       (path, type(data_bf)))
            try:
                data_reg_filtered = {k: v for k, v in data_reg.items() if k != 'bitfields'}
                reg = Register(**data_reg_filtered)
                for data_bf in data_reg['bitfields']:
                    data_bf_filtered = {k: v for k, v in data_bf.items() if k != 'enums'}
                    bf = BitField(**data_bf_filtered)
                    if 'enums' in data_bf.keys():
                        for data_enum in data_bf['enums']:
                            bf.add_enums(EnumValue(**data_enum))
                    reg.add_bitfields(bf)
                self.add_registers(reg)
            except MarauderError:
                raise
            except (ValueError, TypeError) as e:
                raise MarauderError("Can't read register map from file '%s': %s" % (path, e))
