#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Test of examples.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path


# Directories below ``examples`` and the commands their Makefiles run.
# Each command is a list of arguments for the current Python interpreter.
EXAMPLE_COMMANDS = [
    ('api/bitfield', [['bitfield.py']]),
    ('api/config', [['csrconfig.py']]),
    ('api/demo', [['regmap.py']]),
    ('api/enum', [['enumval.py']]),
    ('api/register', [['register.py']]),
    ('api/regmap', [['regmap.py']]),
    ('custom_generator', [['-m', 'marauder_register']]),
    ('regmap_json', [
        ['-m', 'marauder_register', '-t', 'json'],
        ['-m', 'marauder_register'],
    ]),
    ('regmap_txt', [
        ['-m', 'marauder_register', '-t', 'txt'],
        ['-m', 'marauder_register'],
    ]),
    ('regmap_yaml', [
        ['-m', 'marauder_register', '-t', 'yaml'],
        ['-m', 'marauder_register'],
    ]),
]

# Generated artifacts removed by the example Makefiles before generation.
CLEAN_PATTERNS = {
    'api/bitfield': ['*.v', '*.md', '*_img', '__pycache__'],
    'api/config': ['new.csrconfig'],
    'api/demo': ['*.v', '*.md', '*_img', '__pycache__'],
    'api/enum': ['*.v', '*.md', '*_img', '__pycache__'],
    'api/register': ['*.v', '*.md', '*_img', '__pycache__'],
    'api/regmap': ['*.v', '*.md', '*_img', '__pycache__'],
    'custom_generator': ['*.csv', '*.v'],
    'regmap_json': ['csrconfig', '*.json', 'hw', 'doc', 'sw', 'tb'],
    'regmap_txt': ['csrconfig', '*.txt', 'hw', 'doc', 'sw', 'tb'],
    'regmap_yaml': ['csrconfig', '*.yaml', 'hw', 'doc', 'sw', 'tb'],
}


def _remove(path):
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def _clean(path, patterns):
    for pattern in patterns:
        for match in path.glob(pattern):
            _remove(match)


def _run(cmd, cwd, env):
    result = subprocess.run(
        [sys.executable] + cmd,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    assert result.returncode == 0, \
        "Command '%s' failed in '%s':\n%s" % (' '.join(cmd), cwd, result.stdout)


def test_examples(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    examples_path = tmp_path / 'examples'
    shutil.copytree(repo_root / 'examples', examples_path)

    # Make sure the examples can find the repository package regardless of
    # the current working directory. Use os.pathsep for Windows support.
    my_env = os.environ.copy()
    my_env['PYTHONPATH'] = os.pathsep.join(
        [str(repo_root), my_env.get('PYTHONPATH', '')])

    for rel_dir, commands in EXAMPLE_COMMANDS:
        workdir = examples_path / rel_dir
        _clean(workdir, CLEAN_PATTERNS[rel_dir])
        for cmd in commands:
            _run(cmd, workdir, my_env)

    # Smoke checks: the examples really produced their outputs.
    assert (examples_path / 'regmap_json' / 'hw' / 'regs.v').is_file()
    assert (examples_path / 'regmap_txt' / 'hw' / 'regs.vhd').is_file()
    assert (examples_path / 'regmap_yaml' / 'sw' / 'regs.py').is_file()
    assert (examples_path / 'regmap_yaml' / 'tb' / 'regs_tb.py').is_file()
    assert (examples_path / 'custom_generator' / 'regs.csv').is_file()
    assert (examples_path / 'api' / 'demo' / 'regs.v').is_file()
    assert (examples_path / 'api' / 'config' / 'new.csrconfig').is_file()
