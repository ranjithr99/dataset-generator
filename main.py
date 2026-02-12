#!/usr/bin/env python3
"""
Backwards-compatibility shim.
Prefer: datasetgen generate ...  (installed CLI entry point)
"""
from datasetgen.cli import main

if __name__ == '__main__':
    main()
