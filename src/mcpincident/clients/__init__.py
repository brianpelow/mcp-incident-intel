"""API clients. Sample data without credentials, SourceError when a configured call fails."""


class SourceError(RuntimeError):
    """A configured source could not be read. MCP clients see this as a tool error."""
