#!/bin/bash
cd "$(dirname "$0")"; "${PY:-../v/bin/python}" town.py "$@" 2>&1 | grep -vE 'Fra:|INFO|Deprec|use_nodes|^ *$' | tail -40
