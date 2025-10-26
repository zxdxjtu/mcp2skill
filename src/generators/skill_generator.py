"""
SKILL.md generator for Claude Skills.

This module generates the main SKILL.md file with YAML frontmatter
and tool documentation.
"""

import yaml
from typing import Dict, List, Optional, Any
from ..models.mcp_spec import MCPSpecification
from ..models.skill_package import SkillMetadata
from ..models.tool_definition import ToolDefinition, Parameter, Example
from ..utils.text_utils import truncate_text, generate_slug, format_markdown_table, format_code_block, escape_markdown


class SkillGenerator:
    """
    Generate SKILL.md files from MCP specifications.

    Creates the main Skill documentation file with proper YAML frontmatter
    and comprehensive tool documentation.
    """

    def __init__(self, output_mode: str = 'concise'):
        """
        Initialize the SKILL.md generator.

        Args:
            output_mode: 'concise' for minimal docs, 'detailed' for comprehensive docs
        """
        self.output_mode = output_mode
        self.max_description_length = 300 if output_mode == 'concise' else 500
        self.include_examples = output_mode == 'detailed'
        self.include_schemas = output_mode == 'detailed'

    def generate_skill_md(self, spec: MCPSpecification, metadata_overrides: Optional[Dict[str, Any]] = None) -> str:
        """
        Generate complete SKILL.md content.

        Args:
            spec: MCP specification to convert
            metadata_overrides: Optional metadata overrides

        Returns:
            Complete SKILL.md content with frontmatter and documentation
        """
        # Generate metadata
        metadata = self._generate_metadata(spec, metadata_overrides)

        # Generate YAML frontmatter
        frontmatter = self._generate_frontmatter(metadata)

        # Generate main content
        content = self._generate_content(spec)

        # Combine all parts
        return f"{frontmatter}\n{content}"

    def _generate_metadata(
        self,
        spec: MCPSpecification,
        overrides: Optional[Dict[str, Any]] = None
    ) -> SkillMetadata:
        """Generate Skill metadata from MCP spec."""
        # Base metadata from spec
        name = generate_slug(spec.name)
        description = self._generate_skill_description(spec)

        # Apply overrides
        if overrides:
            name = overrides.get('name', name)
            description = overrides.get('description', description)

        # Generate tags from tool categories
        tags = self._generate_tags(spec)
        if overrides and 'tags' in overrides:
            tags = overrides['tags']

        return SkillMetadata(
            name=name,
            description=description,
            version=overrides.get('version') if overrides else spec.version,
            author=overrides.get('author') if overrides else spec.author,
            license=overrides.get('license') if overrides else None,
            tags=tags
        )

    def _generate_skill_description(self, spec: MCPSpecification) -> str:
        """Generate a Claude-appropriate skill description."""
        # Extract key tools for the description
        tool_names = [tool.name for tool in spec.tools[:3]]  # First 3 tools
        if len(spec.tools) > 3:
            tool_names.append(f"{len(spec.tools) - 3} more")

        # Generate description
        desc = f"Use when you need to {spec.description.lower()}. "
        desc += f"Provides tools for: {', '.join(tool_names)}."

        # Ensure it starts with "Use when" (best practice)
        if not desc.startswith("Use when"):
            desc = "Use when " + desc[0].lower() + desc[1:]

        return truncate_text(desc, 300)

    def _generate_tags(self, spec: MCPSpecification) -> List[str]:
        """Generate tags from MCP specification."""
        tags = []

        # Add tags based on tool categories
        categories = set()
        for tool in spec.tools:
            if tool.category:
                categories.add(tool.category.lower().replace(' ', '-'))

        tags.extend(list(categories)[:5])  # Max 5 category tags

        # Add source type tag
        source_tag = spec.source_type.value.replace('_', '-')
        if source_tag not in tags:
            tags.append(source_tag)

        # Add common tags based on tool names
        common_keywords = ['api', 'database', 'file', 'network', 'data', 'automation']
        for keyword in common_keywords:
            if any(keyword in tool.name.lower() for tool in spec.tools):
                if keyword not in tags and len(tags) < 10:
                    tags.append(keyword)

        return tags[:10]  # Maximum 10 tags

    def _generate_frontmatter(self, metadata: SkillMetadata) -> str:
        """Generate YAML frontmatter."""
        # Convert metadata to dict
        data = metadata.model_dump(exclude_none=True)

        # Format YAML with proper style
        yaml_content = yaml.safe_dump(
            data,
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True
        )

        return f"---\n{yaml_content}---"

    def _generate_content(self, spec: MCPSpecification) -> str:
        """Generate main SKILL.md content."""
        sections = []

        # Title and introduction
        sections.append(f"# {spec.name}\n")

        if spec.description:
            sections.append(f"{spec.description}\n")

        # Source information
        sections.append(self._generate_source_section(spec))

        # Tools overview
        sections.append(self._generate_tools_overview(spec))

        # Individual tool documentation
        sections.append(self._generate_tools_documentation(spec))

        # Usage section
        if self.output_mode == 'detailed':
            sections.append(self._generate_usage_section(spec))

        # Notes section
        notes = self._generate_notes_section(spec)
        if notes:
            sections.append(notes)

        return "\n".join(sections)

    def _generate_source_section(self, spec: MCPSpecification) -> str:
        """Generate source information section."""
        content = ["## Source\n"]

        content.append(f"- **Type**: {spec.source_type.value}")
        content.append(f"- **Source**: `{spec.source_path}`")

        if spec.version:
            content.append(f"- **Version**: {spec.version}")

        if spec.author:
            content.append(f"- **Author**: {spec.author}")

        return "\n".join(content) + "\n"

    def _generate_tools_overview(self, spec: MCPSpecification) -> str:
        """Generate tools overview section."""
        content = ["## Tools Overview\n"]

        content.append(f"This skill provides {len(spec.tools)} tools:\n")

        # Group tools by category
        categorized = {}
        uncategorized = []

        for tool in spec.tools:
            if tool.category:
                if tool.category not in categorized:
                    categorized[tool.category] = []
                categorized[tool.category].append(tool)
            else:
                uncategorized.append(tool)

        # List categorized tools
        for category, tools in sorted(categorized.items()):
            content.append(f"### {category}\n")
            for tool in tools:
                desc = truncate_text(tool.description, 80)
                content.append(f"- **{tool.name}**: {desc}")
            content.append("")

        # List uncategorized tools
        if uncategorized:
            if categorized:
                content.append("### Other Tools\n")
            for tool in uncategorized:
                desc = truncate_text(tool.description, 80)
                content.append(f"- **{tool.name}**: {desc}")
            content.append("")

        return "\n".join(content)

    def _generate_tools_documentation(self, spec: MCPSpecification) -> str:
        """Generate detailed documentation for each tool."""
        content = ["## Tool Documentation\n"]

        for tool in spec.tools:
            content.append(self._generate_single_tool_doc(tool))

        return "\n".join(content)

    def _generate_single_tool_doc(self, tool: ToolDefinition) -> str:
        """Generate documentation for a single tool."""
        sections = [f"### {tool.name}\n"]

        # Description
        if tool.detailed_description:
            sections.append(tool.detailed_description)
        else:
            sections.append(tool.description)
        sections.append("")

        # Annotations/badges
        if tool.annotations:
            badges = self._generate_tool_badges(tool.annotations)
            if badges:
                sections.append(badges + "\n")

        # Parameters
        if tool.parameters:
            sections.append(self._generate_parameters_doc(tool.parameters))

        # Return type
        if tool.return_type:
            sections.append(f"**Returns**: `{tool.return_type}`\n")

        # Examples
        if self.include_examples and tool.examples:
            sections.append(self._generate_examples_doc(tool.examples))

        return "\n".join(sections)

    def _generate_tool_badges(self, annotations: Dict[str, Any]) -> str:
        """Generate badge indicators for tool annotations."""
        badges = []

        if annotations.get('deprecated'):
            badges.append("⚠️ **Deprecated**")
        if annotations.get('experimental'):
            badges.append("🧪 **Experimental**")
        if annotations.get('beta'):
            badges.append("β **Beta**")
        if annotations.get('readOnly'):
            badges.append("📖 **Read-only**")
        if annotations.get('destructive'):
            badges.append("⚡ **Destructive**")

        return " | ".join(badges) if badges else ""

    def _generate_parameters_doc(self, parameters: List[Parameter]) -> str:
        """Generate parameters documentation."""
        if not parameters:
            return ""

        content = ["**Parameters**:\n"]

        if self.output_mode == 'concise':
            # Simple bullet list
            for param in parameters:
                req = " *(required)*" if param.required else " *(optional)*"
                desc = truncate_text(param.description, 60)
                content.append(f"- `{param.name}` ({param.type}){req}: {desc}")
        else:
            # Detailed table
            headers = ['Name', 'Type', 'Required', 'Description']
            rows = []

            for param in parameters:
                req = "Yes" if param.required else "No"
                desc = truncate_text(param.description, 100)

                # Add default value if present
                if param.default is not None:
                    desc += f" (default: `{param.default}`)"

                rows.append([
                    f"`{param.name}`",
                    param.type,
                    req,
                    desc
                ])

            content.append(format_markdown_table(headers, rows))

        return "\n".join(content) + "\n"

    def _generate_examples_doc(self, examples: List[Example]) -> str:
        """Generate examples documentation."""
        if not examples:
            return ""

        content = ["**Examples**:\n"]

        for i, example in enumerate(examples[:3], 1):  # Limit to 3 examples
            if example.title:
                content.append(f"*{example.title}*:")
            else:
                content.append(f"*Example {i}*:")

            if example.description:
                content.append(example.description)

            if example.input:
                content.append("```json")
                import json
                content.append(json.dumps(example.input, indent=2))
                content.append("```")

            if example.output:
                content.append("Output:")
                content.append("```json")
                content.append(json.dumps(example.output, indent=2))
                content.append("```")

            content.append("")

        return "\n".join(content)

    def _generate_usage_section(self, spec: MCPSpecification) -> str:
        """Generate usage examples section."""
        content = ["## Usage\n"]

        # Generate sample usage based on common tools
        content.append("Common usage patterns:\n")

        # Find tools that might work together
        tool_groups = self._find_tool_workflows(spec.tools)

        for group_name, tools in tool_groups[:3]:  # Limit to 3 workflows
            content.append(f"### {group_name}\n")
            content.append("```")
            for tool in tools:
                params = self._generate_sample_params(tool)
                content.append(f"{tool.name}({params})")
            content.append("```\n")

        return "\n".join(content)

    def _find_tool_workflows(self, tools: List[ToolDefinition]) -> List[tuple[str, List[ToolDefinition]]]:
        """Find tools that might work together in workflows."""
        workflows = []

        # CRUD operations
        crud_tools = []
        for op in ['create', 'read', 'update', 'delete', 'list', 'get']:
            matching = [t for t in tools if op in t.name.lower()]
            if matching:
                crud_tools.extend(matching[:1])  # One tool per operation

        if len(crud_tools) >= 2:
            workflows.append(("CRUD Operations", crud_tools[:4]))

        # Data processing
        data_tools = []
        for keyword in ['fetch', 'process', 'transform', 'save', 'export']:
            matching = [t for t in tools if keyword in t.name.lower()]
            if matching:
                data_tools.extend(matching[:1])

        if len(data_tools) >= 2:
            workflows.append(("Data Processing", data_tools[:3]))

        # Setup and configuration
        setup_tools = []
        for keyword in ['init', 'config', 'setup', 'connect']:
            matching = [t for t in tools if keyword in t.name.lower()]
            if matching:
                setup_tools.extend(matching[:1])

        if setup_tools:
            workflows.append(("Setup", setup_tools[:2]))

        return workflows

    def _generate_sample_params(self, tool: ToolDefinition) -> str:
        """Generate sample parameters for a tool."""
        if not tool.parameters:
            return ""

        params = []
        for param in tool.parameters[:3]:  # Limit to 3 params
            if param.required:
                if param.type == 'string':
                    params.append(f'{param.name}="example"')
                elif param.type in ['number', 'integer']:
                    params.append(f'{param.name}=123')
                elif param.type == 'boolean':
                    params.append(f'{param.name}=true')
                else:
                    params.append(f'{param.name}={{}}')

        return ", ".join(params)

    def _generate_notes_section(self, spec: MCPSpecification) -> str:
        """Generate notes/warnings section."""
        notes = []

        # Check for deprecated tools
        deprecated = [
            tool.name for tool in spec.tools
            if tool.annotations and tool.annotations.get('deprecated')
        ]
        if deprecated:
            notes.append(f"⚠️ **Deprecated tools**: {', '.join(deprecated)}")

        # Check for destructive tools
        destructive = [
            tool.name for tool in spec.tools
            if tool.annotations and tool.annotations.get('destructive')
        ]
        if destructive:
            notes.append(f"⚡ **Destructive operations**: {', '.join(destructive)} - use with caution")

        # Check for experimental features
        experimental = [
            tool.name for tool in spec.tools
            if tool.annotations and tool.annotations.get('experimental')
        ]
        if experimental:
            notes.append(f"🧪 **Experimental features**: {', '.join(experimental)} - API may change")

        if notes:
            return "## Notes\n\n" + "\n".join(notes) + "\n"

        return ""