import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
import langchain_ollama
import json
from langchain_ollama import ChatOllama
from langchain_core.messages import ToolMessage


SERVERS= {
    "Demo Server": {
      "transport": "stdio",
      "command": "C:\\Users\\hp\\AppData\\Local\\Programs\\Python\\Python313\\python.exe",
      "args": [
        
        "D:\\TY-sem-2\\MCP\\Expense-tracker-mcp-server\\main.py"
      ]
    },
    # "expense": {

    #     "transport":"streamable_http",
    #     "url":"https://expense-remote-server-30.fastmcp.app/mcp"
    # },
    "manim-server": {
        "transport": "stdio",
      "command": "C:\\Users\\hp\\AppData\\Local\\Programs\\Python\\Python313\\python.exe",
      "args": [
        "D:/TY-sem-2/MCP/manim-mcp-server/src/manim_server.py"
      ],
      "env": {
        "MANIM_EXECUTABLE": "C:\\Users\\hp\\AppData\\Local\\Programs\\Python\\Python313\\Scripts\\manim.exe"
      }
    }
}

async def main():
    client=MultiServerMCPClient(SERVERS)
    tools=await client.get_tools()
    
    named_tool={}
    for tool in tools:
        named_tool[tool.name]=tool
    
    llm=ChatOllama(model="llama3.2:3b")
    llm_with_tools=llm.bind_tools(tools)


    prompt="generate a video of a triangle rotating in place using the manim tool"
    response = await llm_with_tools.ainvoke(prompt)


    if not getattr(response, "tool_calls", None):
        print("\nLLM Reply:", response.content)
        return

    tool_messages = []
    for tc in response.tool_calls:
        selected_tool = tc["name"]
        selected_tool_args = tc.get("args") or {}
        selected_tool_id = tc["id"]

        result = await named_tool[selected_tool].ainvoke(selected_tool_args)
        tool_messages.append(ToolMessage(tool_call_id=selected_tool_id, content=json.dumps(result)))
        

    final_response = await llm_with_tools.ainvoke([prompt, response, *tool_messages])
    print(f"Final response: {final_response.content}")
    
if __name__ == "__main__":
    asyncio.run(main())