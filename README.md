# MCP to Skill Converter

Convert MCP (Model Context Protocol) servers to Claude Skills for optimized context usage.

## Overview

This tool helps convert MCP server specifications (which consume 30k+ tokens continuously) into Claude Skills (which use <20% when not activated), dramatically reducing context token usage.

## Features

- 🚀 **Quick Conversion**: Convert any MCP specification to Claude Skill format in seconds
- 📊 **Token Optimization**: Reduce context usage from 30k+ tokens to <20% when inactive
- 🔧 **Multiple Formats**: Support for JSON Schema, Python, and TypeScript MCP sources
- 📦 **Batch Processing**: Convert multiple MCP specifications at once
- ✨ **Enhancement Tools**: Improve existing Skills with examples, categories, and optimizations
- ✅ **Validation**: Built-in validators for both MCP specs and generated Skills
- 📝 **Flexible Documentation**: Concise or detailed output modes

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/mcp2skill.git
cd mcp2skill

# Install dependencies
pip install -r requirements.txt

# Make the CLI executable (optional)
chmod +x mcp2skill.py
```

## Quick Start

### Convert a Single MCP

```bash
# Convert a JSON Schema MCP
python mcp2skill.py convert examples/github-mcp.json

# Convert with custom settings
python mcp2skill.py convert my-mcp.json \
  --output ./skills \
  --mode detailed \
  --name "my-custom-skill"
```

### Validate Before Converting

```bash
# Validate an MCP specification
python mcp2skill.py validate my-mcp.json

# Validate a generated Skill
python mcp2skill.py validate ./skills/my-skill/
```

### Batch Conversion

```bash
# Convert all MCP files in a directory
python mcp2skill.py batch ./mcp-servers -o ./skills

# With parallel processing
python mcp2skill.py batch ./mcp-servers -o ./skills --parallel 4
```

## Supported MCP Formats

### JSON Schema
```json
{
  "name": "example-mcp",
  "tools": {
    "tool_name": {
      "description": "Tool description",
      "parameters": {...}
    }
  }
}
```

### Python
```python
@mcp_tool
def tool_name(param: str) -> dict:
    """Tool description."""
    return {"result": "success"}
```

### TypeScript
```typescript
export function tool_name(param: string): object {
    /** Tool description */
    return { result: "success" };
}
```

## Command Reference

### convert
Convert a single MCP specification to Claude Skill.

```bash
python mcp2skill.py convert <input> [options]

Options:
  -o, --output DIR       Output directory (default: output)
  -n, --name NAME        Custom skill name
  --mode MODE            concise or detailed (default: concise)
  --no-json              Skip JSON schema generation
  --no-zip               Skip ZIP archive creation
  --validate             Validate output after generation
```

### validate
Validate an MCP specification or Claude Skill.

```bash
python mcp2skill.py validate <input> [options]

Options:
  --type TYPE            mcp, skill, or auto (default: auto)
  --strict               Treat warnings as errors
  --json                 Output as JSON
```

### batch
Convert multiple MCP specifications.

```bash
python mcp2skill.py batch <input_dir> [options]

Options:
  -o, --output DIR       Output directory
  --pattern PATTERN      File pattern (default: *)
  --recursive            Search recursively
  --parallel N           Number of workers
  --continue-on-error    Don't stop on errors
```

### enhance
Improve existing Claude Skills.

```bash
python mcp2skill.py enhance <skill_dir> [options]

Options:
  --add-examples         Generate synthetic examples
  --improve-descriptions Enhance descriptions
  --optimize-size        Reduce package size
  --add-categories       Auto-categorize tools
  --validate-schemas     Fix JSON schemas
  --backup               Create backup first
```

## Output Structure

```
output/
└── skill-name/
    ├── SKILL.md           # Main skill file with YAML frontmatter
    ├── references/        # Tool reference documentation
    │   ├── tool1.md
    │   ├── tool1.json
    │   └── ...
    └── metadata.json      # Generation metadata

skill-name.skill.zip       # Optional ZIP archive
```

## Architecture

```
mcp2skill/
├── cli/                   # Command-line interface
│   ├── main.py           # CLI entry point
│   └── commands/         # Command implementations
├── src/
│   ├── parsers/          # MCP format parsers
│   │   ├── json_schema_parser.py
│   │   ├── python_parser.py
│   │   └── typescript_parser.py
│   ├── validators/       # Validation logic
│   │   ├── mcp_validator.py
│   │   └── skill_validator.py
│   ├── generators/       # Skill generators
│   │   ├── skill_generator.py
│   │   ├── reference_generator.py
│   │   └── package_generator.py
│   ├── models/           # Data models
│   └── utils/            # Utilities
├── tests/                # Test suite
└── examples/             # Example MCP specs
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov=cli

# Run specific test file
pytest tests/test_parsers.py
```

### Adding New Parser

1. Create parser class in `src/parsers/`
2. Implement `parse_mcp_spec()` method
3. Register in `ParserFactory`
4. Add tests in `tests/`

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Best Practices

1. **Validate First**: Always validate MCP specs before conversion
2. **Use Concise Mode**: Keeps Skills under size limits
3. **Add Examples**: Helps Claude understand tool usage
4. **Categorize Tools**: Improves organization
5. **Test Locally**: Verify Skills work before deployment

## Troubleshooting

### Common Issues

- **"No tools found"**: Ensure MCP has tool definitions
- **"Invalid identifier"**: Use snake_case for names
- **"Size limit exceeded"**: Use concise mode or optimize
- **"Parse error"**: Check source file syntax

### Debug Mode

```bash
# Enable verbose output
python mcp2skill.py --verbose convert my-mcp.json
```

## Status

✅ **Phase 3 MVP Complete** - All core functionality implemented

**Implemented Features**:
- ✅ JSON Schema, Python, and TypeScript parsers
- ✅ MCP and Skill validators
- ✅ SKILL.md and reference generators
- ✅ Complete package generator with ZIP support
- ✅ CLI with convert, validate, batch, and enhance commands
- ✅ Comprehensive test suite
- ✅ Example MCP specifications

**Ready for Use**: The tool is fully functional and ready for converting MCP servers to Claude Skills.

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Claude Skills documentation and examples
- MCP (Model Context Protocol) specification
- Skill_Seekers reference implementation