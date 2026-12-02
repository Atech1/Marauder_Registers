#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Control and status register
"""

from . import utils
from .exceptions import MarauderError


class Register():
    """Control and status register.

    :param name: Register name
    :type name: str
    :param description: Register description
    :type description: str
    :param address: Register address
    :type address: int, None
    """

    def __init__(self, name='csr0', description='Control and status register 0', address=None, **args):
        self._bitfields = []
        self._globcfg = None  # bound by RegisterMap when the object is added to a register map

        self.name = name
        self.description = description
        self.address = address
        self.etc = args

    def set_globcfg(self, globcfg):
        """Bind a global configuration to the object and all of its bit fields.

        It is done automatically for all objects inside a register map.
        """
        self._globcfg = globcfg
        for bf in self._bitfields:
            bf.set_globcfg(globcfg)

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
        return 'Register(%s, %s, %s)' % (repr(self.name), repr(self.description), repr(self.address))

    def __str__(self):
        return self.as_str()

    def as_str(self, indent=''):
        """Create an indented string with the information about the register."""
        inner_indent = indent + '  '
        bitfields = [bf.as_str(inner_indent) for bf in self.bitfields]
        bitfields_str = '\n'.join(bitfields) if bitfields else inner_indent + 'empty'
        reg_str = indent + '(0x%x) %s: %s\n' % (self.address, self.name, self.description)
        reg_str += bitfields_str
        return reg_str

    def as_dict(self):
        """Create a dictionary with the key attributes of the register."""
        d = {
            'name': self.name,
            'description': self.description,
            'address': self.address,
            'bitfields': [bf.as_dict() for bf in self.bitfields]
        }
        d.update(self.etc)
        return d

    def __len__(self):
        """Calculate number of bit fields inside register"""
        return len(self._bitfields)

    def __iter__(self):
        """Create iterator over bit fields """
        return iter(self._bitfields)

    def __getitem__(self, key):
        """Get bit field by name or index"""
        try:
            if utils.is_str(key):
                case = self._globcfg['force_name_case'] if self._globcfg is not None else None
                key = utils.force_name_case(key, case)
                return next(bf for bf in self if bf.name == key)
            else:
                return self._bitfields[key]
        except (StopIteration, TypeError, KeyError, IndexError):
            raise KeyError("There is no bit field with the name/index '%s' in the '%s' register!" % (key, self.name))

    def __setitem__(self, key, value):
        """Set bit field by key"""
        raise KeyError("Not able to set '%s' bit field directly in the '%s' register!"
                       " Try to use add_bitfields() method." % (key, self.name))

    @property
    def name(self):
        """Name of the register."""
        case = self._globcfg['force_name_case'] if self._globcfg is not None else None
        return utils.force_name_case(self._name, case)

    @name.setter
    def name(self, value):
        if not utils.is_str(value):
            raise MarauderError("'name' attribute has to be 'str', but '%s' provided for the register!" % type(value))
        self._name = value

    @property
    def address(self):
        """Address of the register."""
        return self._address

    @address.setter
    def address(self, value):
        self._address = utils.str2int(value)

    @property
    def description(self):
        """Description of the register."""
        return self._description

    @description.setter
    def description(self, value):
        if not utils.is_str(value):
            raise MarauderError("'description' attribute has to be 'str', but '%s' provided for '%s' register!" %
                               (type(value), self.name))
        self._description = value

    @property
    def bitfield_names(self):
        """List with all bit field names."""
        return [bf.name for bf in self]

    @property
    def bitfields(self):
        """List with bit field objects."""
        return self._bitfields

    def add_bitfields(self, new_bitfields):
        """Add bit field or list of bit feilds.

        Bit fields are automatically sorted and stored in the ascending order of msb attributes.

        :raises MarauderError: if a bit field conflicts with bit fields already present in the register
        """
        # hack to handle single elements
        new_bitfields = utils.listify(new_bitfields)

        # add bit fields to list one by one
        for bf in new_bitfields:
            # bind a global configuration of the owner to the bit field if the register is already bound
            if self._globcfg is not None:
                bf.set_globcfg(self._globcfg)
            # check name uniqueness
            bitfield_names = [utils.cmp_name(name, self._globcfg)
                              for name in self.bitfield_names]
            if utils.cmp_name(bf.name, self._globcfg) in bitfield_names:
                raise MarauderError("Bit field with name '%s' is already present in '%s' register!" %
                                   (bf.name, self.name))
            # check fields overlapping, same rules as in validate()
            check_bf_overlaps(self, bf)
            # insert bit field so that ascending msb order is not broken
            try:
                bf_idx = next(i for i, old_bf in enumerate(self._bitfields) if old_bf.msb > bf.msb)
                self._bitfields.insert(bf_idx, bf)
            except StopIteration:
                # when bit field list is empty or all bit field msb positions are less than the current one
                self._bitfields.append(bf)
        return self

    @property
    def reset(self):
        """Reset value of the register after reset."""
        init = 0
        for bf in self:
            init |= bf.reset << bf.lsb
        return init

    @property
    def access(self):
        """Register access mode, based on bitfields."""
        accesses = list(set([bf.access for bf in self.bitfields]))
        if len(accesses) == 1:
            return accesses[0][:2]
        else:
            return 'rw'

    def validate(self):
        """Validate parameters of the register.

        :raises MarauderError: on any problem with register or bit field attributes
        """
        # name
        if not self.name:
            raise MarauderError("Empty register name is not allowed!")
        if not utils.is_first_letter(self.name):
            raise MarauderError("'name' value '%s' for the register is wrong! Must start from a letter." % (self.name))

        # address
        if not utils.is_non_neg_int(self.address):
            raise MarauderError("Address value '%s' for '%s' is wrong! Only non-negative integers are allowed." %
                               (self.address, self.name))

        # bit field names must be unique
        cmp_names = [utils.cmp_name(name, self._globcfg) for name in self.bitfield_names]
        for bf in self._bitfields:
            if cmp_names.count(utils.cmp_name(bf.name, self._globcfg)) != 1:
                raise MarauderError("Bitfield '%s' name is not unique!" % (bf.name))

        # bit fields overlapping, same rules as in add_bitfields()
        for bf in self._bitfields:
            check_bf_overlaps(self, bf, skip_name=bf.name)

        # bit fields
        for bf in self.bitfields:
            bf.validate()


def check_bf_overlaps(register, bitfield, skip_name=None):
    """Check that a bit field does not overlap with other bit fields of a register.

    Shared check used by :meth:`Register.add_bitfields` and :meth:`Register.validate`
    so that bit field overlap rules live in a single place.

    :param register: register with bit fields to check against
    :param bitfield: bit field to check
    :param skip_name: name of a bit field to skip (itself during full validation)
    :raises MarauderError: on any overlap
    """
    conflicts = [old_bf.name for old_bf in register
                 if old_bf.name != skip_name and set(old_bf.bits) & set(bitfield.bits)]
    if conflicts:
        raise MarauderError("Position and size of a bit field '%s' conflicts with other bit field(s): %s!" %
                           (bitfield.name, conflicts))
