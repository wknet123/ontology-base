"""MCP smoke test: connect over streamable HTTP, list tools, call search/readiness."""
import asyncio
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = os.environ.get('MCP_URL', 'http://127.0.0.1:3003/mcp')


async def main():
    async with streamablehttp_client(URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print('TOOLS:', [t.name for t in tools.tools])
            ready = await session.call_tool('check_readiness', {})
            print('READY:', ready.content[0].text[:200])
            res = await session.call_tool('search_ontology', {'query': '合同', 'mode': 'cross_domain'})
            print('SEARCH:', res.content[0].text[:400])


if __name__ == '__main__':
    asyncio.run(main())
