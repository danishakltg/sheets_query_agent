import asyncio
import sys
import os
from dotenv import load_dotenv

# Reconfigure stdout to use UTF-8
sys.stdout.reconfigure(encoding='utf-8')

# Import agent configurations
import data_layer
import memory_layer
from google.antigravity import Agent, LocalAgentConfig
from agent import (
    list_spreadsheet_tabs,
    get_sheet_columns,
    get_sheet_records,
    search_sheet_records,
    add_record_to_sheet,
    view_session_history,
    clear_agent_cache
)

async def test_agent():
    load_dotenv()
    
    print("[Verification] Starting Automated Test of Sheets Work IQ Agent...")
    print(f"[Verification] Connection Mode: {'[MOCK MODE]' if os.getenv('MOCK_MODE', 'True').lower() == 'true' else '[LIVE]'}")
    
    config = LocalAgentConfig(
        system_instructions=(
            "You are a Worksheet Querying Agent designed with the Work IQ architecture.\n"
            "Your job is to assist users in querying, searching, and summarizing spreadsheet data.\n"
            "Follow the tools provided. When answering, use markdown tables."
        ),
        tools=[
            list_spreadsheet_tabs,
            get_sheet_columns,
            get_sheet_records,
            search_sheet_records,
            add_record_to_sheet,
            view_session_history,
            clear_agent_cache
        ]
    )

    async with Agent(config) as agent:
        # Prompt 1: Get tabs and schema
        prompt = "What sheets are available in the spreadsheet, and what are their headers?"
        print(f"\nPrompt: {prompt}")
        response = await agent.chat(prompt)
        async for token in response:
            print(token, end="", flush=True)
        print()

        # Prompt 2: Query specific records (triggers caching)
        prompt = "Show me the list of electronics items and their stock."
        print(f"\nPrompt: {prompt}")
        response = await agent.chat(prompt)
        async for token in response:
            print(token, end="", flush=True)
        print()

        # Prompt 3: Check memory history
        prompt = "What actions have been logged in your memory history so far?"
        print(f"\nPrompt: {prompt}")
        response = await agent.chat(prompt)
        async for token in response:
            print(token, end="", flush=True)
        print()

if __name__ == "__main__":
    asyncio.run(test_agent())
