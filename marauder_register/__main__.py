#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Run Marauder from command line with arguments.
"""

import sys
import os
import argparse
from pathlib import Path
import marauder_register
from . import utils
from .exceptions import MarauderError
from contextlib import contextmanager
import importlib.util

__all__ = ['main']


@contextmanager
def cwd(path):
    oldpwd = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(oldpwd)


class ArgumentParser(argparse.ArgumentParser):
    """Inherit ArgumentParser to override the behaviour of error method."""

    def error(self, message):
        self.print_help(sys.stderr)
        self.exit(2, '\n%s: error: %s\n' % (self.prog, message))


def parse_arguments():
    """Parse and validate arguments."""
    parser = ArgumentParser(prog=marauder_register.__title__,
                            description=marauder_register.__description__)
    parser.add_argument('-v', '--version',
                        action='version',
                        version='%(prog)s v' + marauder_register.__version__)
    parser.add_argument(metavar='WORKDIR',
                        nargs='?',
                        dest='workdir_path',
                        default=os.getcwd(),
                        help='working directory (default is the current directory)')
    parser.add_argument('-r',
                        metavar='REGMAP',
                        dest='regmap_path',
                        help='read register map from file')
    parser.add_argument('-c',
                        metavar='CONFIG',
                        dest='config_path',
                        help='read configuration from file')
    template_choices = ['json', 'yaml', 'txt']
    parser.add_argument('-t',
                        metavar='FORMAT',
                        choices=template_choices,
                        dest='template_format',
                        help='create templates (choose from %s)' % ', '.join(template_choices))
    return parser.parse_args()


def generate_templates(format):
    print("... templates format: '%s'" % format)
    # global configuration
    globcfg = marauder_register.config.default_globcfg()
    globcfg['data_width'] = 32
    globcfg['address_width'] = 16
    globcfg['register_reset'] = 'sync_pos'

    # targets
    targets = {}
    targets.update(marauder_register.generators.Verilog(path="hw/regs.v").make_target('v_module'))
    targets.update(marauder_register.generators.Vhdl(path="hw/regs.vhd").make_target('vhdl_module'))
    targets.update(marauder_register.generators.VerilogHeader(path="hw/regs.vh").make_target('v_header'))
    targets.update(marauder_register.generators.SystemVerilogPackage(path="hw/regs_pkg.sv").make_target('sv_pkg'))
    targets.update(marauder_register.generators.Python(path="sw/regs.py").make_target('py'))
    targets.update(marauder_register.generators.CHeader(path="sw/regs.h").make_target('c_header'))
    targets.update(marauder_register.generators.Markdown(path="doc/regs.md", image_dir="md_img").make_target('md_doc'))
    targets.update(marauder_register.generators.Asciidoc(
        path="doc/regs.adoc", image_dir="adoc_img").make_target('asciidoc_doc'))
    targets.update(marauder_register.generators.CocotbBench(
        path="tb/regs_tb.py", interface="axil").make_target('regs_tb'))

    # create templates
    if format == 'txt':
        rmap = marauder_register.utils.create_template_simple(globcfg)
    else:
        rmap = marauder_register.utils.create_template(globcfg)
    # register map template
    if format == 'json':
        gen = marauder_register.generators.Json(rmap, path='regs.json', globcfg=globcfg)
        regmap_path = 'regs.json'
    elif format == 'yaml':
        gen = marauder_register.generators.Yaml(rmap, path='regs.yaml', globcfg=globcfg)
        regmap_path = 'regs.yaml'
    elif format == 'txt':
        gen = marauder_register.generators.Txt(rmap, path='regs.txt', globcfg=globcfg)
        regmap_path = 'regs.txt'
    print("... generate register map file '%s'" % regmap_path)
    gen.generate()
    # configuration file template
    config_path = 'csrconfig'
    globcfg['regmap_path'] = regmap_path
    print("... generate configuration file '%s'" % config_path)
    marauder_register.config.write_csrconfig(config_path, globcfg, targets)


def die(msg):
    print("Error: %s" % msg)
    exit(1)


def finish():
    print('Success!')
    exit(0)


def app(args):
    print("... set working directory '%s'" % args.workdir_path)

    # check if teplates are needed
    if args.template_format:
        generate_templates(args.template_format)
        finish()

    # check if configuration file path was provided
    if args.config_path:
        config_path = Path(args.config_path)
    else:
        config_path = Path('csrconfig')
    # check it existance
    if not config_path.is_file():
        die("Can't find configuration file '%s'!" % config_path)
    # try to read it
    print("... read configuration file '%s'" % config_path)
    try:
        globcfg, targets = marauder_register.config.read_csrconfig(config_path)
    except MarauderError as e:
        die(e)

    # check if regiter map file path was provided
    if args.regmap_path:
        regmap_path = Path(args.regmap_path)
        globcfg['regmap_path'] = regmap_path
    elif 'regmap_path' in globcfg.keys():
        regmap_path = Path(globcfg['regmap_path'])
    else:
        regmap_path = None
        print("Warning: No register map file was specified!")

    if regmap_path:
        # check it existance
        if not regmap_path.is_file():
            die("Can't find register map file '%s'!" % regmap_path)
        # try to read it
        print("... read register map file '%s'" % regmap_path)
        rmap = marauder_register.RegisterMap(globcfg)
        try:
            rmap.read_file(regmap_path)
            print("... validate register map")
            rmap.validate()
        except MarauderError as e:
            die(e)
    else:
        rmap = None

    # make targets
    if not targets:
        die("No targets were specified! Nothing to do!")
    for t in targets:
        print("... make '%s': " % t, end='')
        if 'generator' not in targets[t].keys():
            die("No generator was specified for the target!")

        if '.py::' in targets[t]['generator']:
            custom_module_path, custom_generator_name = targets[t]['generator'].split('::')
            custom_module_name = utils.get_file_name(custom_module_path)
            if not Path(custom_module_path).is_file():
                die("Can't find custom generator module file '%s'!" % custom_module_path)
            spec = importlib.util.spec_from_file_location(custom_module_name, custom_module_path)
            custom_module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(custom_module)
            except MarauderError as e:
                die(e)
            try:
                gen_obj = getattr(custom_module, custom_generator_name)
                gen_name = custom_generator_name
            except AttributeError:
                die("Generator '%s' from module '%s' does not exist!" % (custom_generator_name, custom_module_path))
        else:
            gen_name = targets[t]['generator']
            try:
                gen_obj = getattr(marauder_register.generators, gen_name)
            except AttributeError:
                die("Generator '%s' does not exist!" % gen_name)

        gen_args = dict(targets[t])
        print("%s -> '%s': " % (gen_name, gen_args['path']))
        # a global configuration is passed to all generators explicitly;
        # per-target 'globcfg' value from a configuration file is not supported and is ignored
        gen_args.pop('globcfg', None)
        try:
            gen_obj(rmap, globcfg=globcfg, **gen_args).generate()
        except MarauderError as e:
            die(e)
        except ValueError as e:
            die(e)
        except TypeError as e:
            die("Generator '%s' was called with wrong arguments: %s" % (gen_name, e))


def main():
    """Program main"""
    # parse arguments
    args = parse_arguments()

    # do all the things inside working directory
    args.workdir_path = str(Path(args.workdir_path).absolute())
    with cwd(args.workdir_path):
        app(args)
    finish()


if __name__ == '__main__':
    main()
