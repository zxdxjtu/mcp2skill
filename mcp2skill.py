#!/usr/bin/env python3
"""
MCP to Skill Converter

Main entry point for the mcp2skill command-line tool.
Converts MCP (Model Context Protocol) servers to Claude Skills.
"""

import sys
from cli.main import main

if __name__ == '__main__':
    sys.exit(main())