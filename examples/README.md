# MCP to Skill Examples

This directory contains example MCP specifications that can be converted to Claude Skills using the `mcp2skill` tool.

## Example Files

- `github-mcp.json` - A comprehensive GitHub MCP server specification with repository, issue, and pull request management tools

## Usage Examples

### Convert a Single MCP File

```bash
# Basic conversion
mcp2skill convert examples/github-mcp.json

# With custom output directory
mcp2skill convert examples/github-mcp.json -o ./my-skills

# Generate detailed documentation
mcp2skill convert examples/github-mcp.json --mode detailed

# Add custom metadata
mcp2skill convert examples/github-mcp.json \
  --name "my-github-skill" \
  --description "Use when you need to interact with GitHub repositories" \
  --author "Your Name" \
  --tags github api automation
```

### Validate an MCP Specification

```bash
# Validate before conversion
mcp2skill validate examples/github-mcp.json

# Strict validation (warnings become errors)
mcp2skill validate examples/github-mcp.json --strict

# Output as JSON
mcp2skill validate examples/github-mcp.json --json
```

### Batch Convert Multiple Files

```bash
# Convert all JSON files in examples directory
mcp2skill batch examples -o ./skills --pattern "*.json"

# Recursive search with parallel processing
mcp2skill batch examples -o ./skills --recursive --parallel 4

# Continue on error
mcp2skill batch examples -o ./skills --continue-on-error
```

### Enhance an Existing Skill

```bash
# Add examples to tools
mcp2skill enhance ./skills/github-mcp --add-examples

# Improve descriptions
mcp2skill enhance ./skills/github-mcp --improve-descriptions

# Optimize package size
mcp2skill enhance ./skills/github-mcp --optimize-size

# All enhancements with backup
mcp2skill enhance ./skills/github-mcp \
  --add-examples \
  --improve-descriptions \
  --add-categories \
  --backup
```

## Creating Your Own MCP Specifications

### JSON Schema Format

Create a JSON file with the following structure:

```json
{
  "name": "your-mcp-name",
  "description": "Description of your MCP server",
  "version": "1.0.0",
  "tools": {
    "tool_name": {
      "description": "What this tool does",
      "category": "Tool Category",
      "parameters": {
        "type": "object",
        "properties": {
          "param1": {
            "type": "string",
            "description": "Parameter description"
          }
        },
        "required": ["param1"]
      },
      "returns": {
        "type": "object",
        "description": "Return value description"
      },
      "examples": [
        {
          "title": "Example usage",
          "input": {"param1": "value"},
          "output": {"result": "success"}
        }
      ]
    }
  }
}
```

### Python Format

Create a Python module with MCP tool functions:

```python
"""Your MCP server description."""

__mcp_name__ = "your-mcp-name"
__mcp_version__ = "1.0.0"
__mcp_description__ = "MCP server description"

@mcp_tool
def tool_name(param1: str, param2: int = 10) -> dict:
    """
    Tool description.

    Args:
        param1: First parameter
        param2: Second parameter (optional)

    Returns:
        dict: Result dictionary
    """
    return {"result": "success"}
```

### TypeScript Format

Create a TypeScript file with MCP tools:

```typescript
/**
 * Your MCP server
 */

export const MCP_NAME = "your-mcp-name";
export const MCP_VERSION = "1.0.0";

export class YourTools {
    /**
     * Tool description
     * @param param1 - First parameter
     * @param param2 - Second parameter
     * @returns Result object
     */
    public toolName(param1: string, param2?: number): object {
        return { result: "success" };
    }
}
```

## Output Structure

After conversion, you'll get a Skill package with the following structure:

```
output/
└── your-skill-name/
    ├── SKILL.md                 # Main skill file with YAML frontmatter
    ├── references/              # Tool reference documentation
    │   ├── tool1.md
    │   ├── tool1.json          # Optional JSON schema
    │   ├── tool2.md
    │   └── tool2.json
    └── metadata.json           # Generation metadata

your-skill-name.skill.zip      # Optional ZIP archive
```

## Tips

1. **Start with validation**: Always validate your MCP specification before conversion
2. **Use concise mode**: For most Skills, concise mode keeps the package under size limits
3. **Add examples**: Tools with examples are easier for Claude to understand and use
4. **Categorize tools**: Group related tools with categories for better organization
5. **Test incrementally**: Convert and test one MCP at a time before batch processing

## Troubleshooting

### Common Issues

1. **"No tools found"**: Ensure your MCP specification has at least one tool defined
2. **"Invalid identifier"**: Tool and parameter names should use snake_case (lowercase with underscores)
3. **"Package exceeds size limit"**: Use `--mode concise` or `--optimize-size` enhancement
4. **"Invalid JSON"**: Validate your JSON syntax with a JSON validator first

### Getting Help

For more information, run:
```bash
mcp2skill --help
mcp2skill convert --help
```