import sys

print("Checking google-adk MCP imports...")

try:
    from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
    print("Success: Imported MCPToolset from google.adk.tools.mcp_tool.mcp_toolset")
except ImportError as e:
    print("Failed to import MCPToolset:", e)

try:
    from google.adk.tools.mcp_tool.mcp_toolset import StdioServerParameters
    print("Success: Imported StdioServerParameters from google.adk.tools.mcp_tool.mcp_toolset")
except ImportError as e:
    print("Failed to import StdioServerParameters:", e)

try:
    from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
    print("Success: Imported StdioConnectionParams from google.adk.tools.mcp_tool.mcp_session_manager")
except ImportError as e:
    print("Failed to import StdioConnectionParams:", e)
