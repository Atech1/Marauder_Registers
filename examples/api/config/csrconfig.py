#!/usr/bin/env python3
# -*- coding: utf-8 -*-

""" Demostration of config API
"""

from marauder_register import config, generators

# read csrconfig
globcfg, targets = config.read_csrconfig("csrconfig")
config.validate_globcfg(globcfg)
print(globcfg)
print(targets)

# add targets
targets.update(generators.VerilogHeader(path="regs.vh").make_target('v_header'))

# add extra properties to a target (unknown options are not allowed in the global configuration)
targets['target_bar']['the_answer'] = 58

# write it to the file
config.write_csrconfig("new.csrconfig", globcfg, targets)
