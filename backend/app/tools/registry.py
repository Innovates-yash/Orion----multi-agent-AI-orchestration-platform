"""Tool registry for managing available tools."""
from typing import Dict, List, Optional, Any


class BaseTool:
    """Base class for all tools."""
    
    name: str
    description: str
    
    async def execute(self, *args, **kwargs) -> Any:
        """Execute the tool."""
        raise NotImplementedError


class ToolRegistry:
    """Registry for managing and accessing tools."""
    
    def __init__(self):
        """Initialize empty tool registry."""
        self.tools: Dict[str, BaseTool] = {}
    
    def register(self, name: str, tool: BaseTool) -> None:
        """
        Register a tool in the registry.
        
        Args:
            name: Tool name identifier
            tool: Tool instance
        """
        self.tools[name] = tool
    
    def get(self, name: str) -> Optional[BaseTool]:
        """
        Get a tool by name.
        
        Args:
            name: Tool name identifier
            
        Returns:
            Tool instance if found, None otherwise
        """
        return self.tools.get(name)
    
    def list_tools(self) -> List[str]:
        """
        List all registered tool names.
        
        Returns:
            List of tool names
        """
        return list(self.tools.keys())


registry = ToolRegistry()
