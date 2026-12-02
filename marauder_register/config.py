#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Module to operate with Marauder configuration files

Global configuration is not stored as a module state anymore: a valid
``globcfg`` dictionary is passed explicitly wherever it is needed
(:class:`marauder_register.RegisterMap`, generators) with :func:`default_globcfg`
used as a source of default values.
"""

import configparser
from . import utils
from .exceptions import MarauderError


def default_globcfg():
    """Create a global configuration with parameters by default."""
    return {
        "base_address": 0,
        "data_width": 32,
        "address_width": 16,
        "register_reset": "sync_pos",
        "address_increment": "none",
        "address_alignment": "data_width",
        "force_name_case": "none",
    }


def read_csrconfig(cfgpath):
    """Parse Marauder configuration file. Return two dictionaries: global configuration and targets."""
    with open(cfgpath, 'r', encoding='utf-8') as f:
        cfg = configparser.ConfigParser()
        cfg.read_file(f)

    # parse global config
    globcfg = default_globcfg()
    if 'globcfg' in cfg.sections():
        globcfg.update(dict(cfg['globcfg']))
        try:
            globcfg["base_address"] = utils.str2int(globcfg["base_address"])
            globcfg["data_width"] = utils.str2int(globcfg["data_width"])
            globcfg["address_width"] = utils.str2int(globcfg["address_width"])
            try:
                globcfg["address_increment"] = utils.str2int(globcfg["address_increment"])
            except ValueError:
                pass
            try:
                globcfg["address_alignment"] = utils.str2int(globcfg["address_alignment"])
            except ValueError:
                pass
        except ValueError as e:
            raise MarauderError("Can't parse integer value in the '[globcfg]' section of the file '%s': %s" %
                               (cfgpath, e))
        validate_globcfg(globcfg)

    # parse targets
    targets = {}
    for target_name in [name for name in cfg.sections() if name != 'globcfg']:
        if 'generator' in dict(cfg[target_name]).keys():
            targets[target_name] = dict(cfg[target_name])

    return globcfg, targets


def write_csrconfig(cfgpath, globcfg, targets):
    """Save Marauder configuration file."""
    with open(cfgpath, 'w', encoding='utf-8') as f:
        cfg = configparser.ConfigParser()
        data = {'globcfg': globcfg}
        data.update(targets)
        cfg.read_dict(data)
        cfg.write(f)


def validate_globcfg(globcfg):
    """Validate a dictionary with global configuration.

    :param globcfg: dictionary with global configuration.
        The 'regmap_path' option is allowed in addition to the options of :func:`default_globcfg`.
    :raises MarauderError: on any problem with global configuration values
    """
    # unknown options
    known_options = set(default_globcfg()) | {'regmap_path'}
    unknown = sorted(k for k in globcfg.keys() if k not in known_options)
    if unknown:
        raise MarauderError("Unknown option(s) %s in the global configuration! Check spelling." % unknown)

    # base_address
    if not utils.is_non_neg_int(globcfg.get("base_address")):
        raise MarauderError("Wrong value for 'base_address'='%s'. Must be a non negative integer." %
                           globcfg.get("base_address"))

    # data_width
    if not utils.is_non_neg_int(globcfg.get("data_width")):
        raise MarauderError("Wrong value for 'data_width'='%s'. Must be a non negative integer." %
                           globcfg.get("data_width"))

    # address_width
    if not utils.is_non_neg_int(globcfg.get("address_width")):
        raise MarauderError("Wrong value for 'address_width'='%s'. Must be a non negative integer." %
                           globcfg.get("address_width"))

    # register_reset
    register_reset_allowed = ['sync_pos', 'sync_neg', 'async_pos', 'async_neg']
    if globcfg.get("register_reset") not in register_reset_allowed:
        raise MarauderError("Wrong value for 'register_reset'='%s'. Must be one of this: %s." %
                           (globcfg.get("register_reset"), register_reset_allowed))

    # address_increment
    address_increment_alowed = ['none', 'data_width']
    if (globcfg.get("address_increment") not in address_increment_alowed and
            not utils.is_non_neg_int(globcfg.get("address_increment"))):
        raise MarauderError(
            "Wrong value for 'address_increment'='%s'. "
            "Must be one of this: %s or a non negative integer." % (
                globcfg.get("address_increment"), address_increment_alowed))

    # address_alignment
    address_alignment_alowed = ['none', 'data_width']
    if (globcfg.get("address_alignment") not in address_alignment_alowed and
            not utils.is_non_neg_int(globcfg.get("address_alignment"))):
        raise MarauderError(
            "Wrong value for 'address_alignment'='%s'. "
            "Must be one of this: %s or a non negative integer." % (
                globcfg.get("address_alignment"), address_alignment_alowed))

    # force_name_case
    force_name_case_allowed = ['lower', 'upper', 'none']
    if globcfg.get("force_name_case") not in force_name_case_allowed:
        raise MarauderError("Wrong value for 'force_name_case'='%s'. Must be one of this: %s." %
                           (globcfg.get("force_name_case"), force_name_case_allowed))
