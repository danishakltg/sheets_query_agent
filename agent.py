import asyncio
import sys
import os
from typing import List, Dict, Any
from dotenv import load_dotenv

# Reconfigure stdout to use UTF-8 to prevent encoding crashes with special spreadsheet characters
sys.stdout.reconfigure(encoding='utf-8')

# Import our custom layers (Work IQ pattern)
import data_layer
import memory_layer

# Configure agent
from google.antigravity import Agent, LocalAgentConfig

# --- STEP 1: Define Context-Aware Tools (Orchestrating Data & Memory Layers) ---

def list_spreadsheet_tabs() -> List[str]:
    """
    Lists all sheets/tabs available in the Google Spreadsheet.
    Utilizes the memory layer to log the action.
    """
    tabs = data_layer.query_sheet_tabs()
    memory_layer.log_agent_action("List Tabs", f"Found tabs: {', '.join(tabs)}")
    return tabs


def get_sheet_columns(sheet_name: str) -> List[str]:
    """
    Gets the column headers (schema) for the specified worksheet.
    Logs the schema discovery operation in memory.
    """
    # Try reading from cache first (if the full sheet is cached, we get headers from it)
    cached_data = memory_layer.get_memory_layer().get_cached_data(sheet_name)
    if cached_data and len(cached_data) > 0:
        headers = list(cached_data[0].keys())
        memory_layer.log_agent_action("Get Columns (Cache Hit)", f"Retrieved schema for '{sheet_name}' from cache.")
        return headers

    headers = data_layer.query_sheet_headers(sheet_name)
    memory_layer.log_agent_action("Get Columns (Live)", f"Fetched schema for '{sheet_name}' from data source.")
    return headers


def get_sheet_records(sheet_name: str) -> List[Dict[str, Any]]:
    """
    Retrieves all row records from the specified worksheet.
    Implements caching (Memory Layer) to minimize Google Sheets API quota usage.
    """
    mem = memory_layer.get_memory_layer()
    
    # Check cache first (Memory Layer)
    cached_data = mem.get_cached_data(sheet_name)
    if cached_data is not None:
        memory_layer.log_agent_action("Fetch Records (Cache Hit)", f"Retrieved {len(cached_data)} rows for '{sheet_name}' from cache.")
        return cached_data

    # Fetch from live source (Data Layer)
    records = data_layer.query_sheet_all_data(sheet_name)
    
    # Save to cache (Memory Layer)
    mem.set_cached_data(sheet_name, records)
    memory_layer.log_agent_action("Fetch Records (Live)", f"Fetched {len(records)} rows for '{sheet_name}' and cached them.")
    return records


def search_sheet_records(sheet_name: str, column_name: str, query_value: str) -> List[Dict[str, Any]]:
    """
    Filters rows in the sheet where the specified column contains the query value.
    Leverages cached data if available to avoid calling the Google Sheets API.
    """
    mem = memory_layer.get_memory_layer()
    
    # Check if we have the full sheet cached
    cached_data = mem.get_cached_data(sheet_name)
    if cached_data is not None:
        memory_layer.log_agent_action("Search Records (Cache Hit)", f"Filtering cached data for '{sheet_name}' where '{column_name}' contains '{query_value}'.")
        filtered = []
        for r in cached_data:
            val = str(r.get(column_name, "")).lower()
            if query_value.lower() in val:
                filtered.append(r)
        return filtered

    # Fetch from live source via data layer and cache it
    print(f"[Agent Tool] Cache miss for '{sheet_name}' during search. Fetching sheet...")
    records = get_sheet_records(sheet_name)
    filtered = []
    for r in records:
        val = str(r.get(column_name, "")).lower()
        if query_value.lower() in val:
            filtered.append(r)
    return filtered


def add_record_to_sheet(sheet_name: str, values: List[Any]) -> str:
    """
    Appends a new row of data to the Google sheet.
    Invalidates the memory cache for that sheet to ensure consistency.
    """
    # Append row via data layer
    result = data_layer.add_row_to_sheet(sheet_name, values)
    
    # Invalidate the cache (Memory Layer) to ensure subsequent queries fetch the new data
    mem = memory_layer.get_memory_layer()
    if sheet_name in mem.cache:
        del mem.cache[sheet_name]
        print(f"[Memory Layer] Cache invalidated for sheet '{sheet_name}' due to write operation.")
        
    memory_layer.log_agent_action("Add Record", f"Appended values {values} to '{sheet_name}' and cleared its cache.")
    return result


def view_session_history() -> List[Dict[str, Any]]:
    """
    Retrieves the agent's action and query history logs for this session.
    This helps understand what operations the agent has performed.
    """
    return memory_layer.get_agent_history()


def clear_agent_cache() -> str:
    """
    Clears the local data cache.
    Forces all subsequent reads to query Google Sheets directly.
    """
    return memory_layer.clear_memory_cache()


# --- STEP 2: Configure and Start the Agent ---

async def main():
    # Load environment variables (contains SPREADSHEET_ID, GEMINI_API_KEY, etc.)
    load_dotenv()
    
    sheet_id = os.getenv("SPREADSHEET_ID", "1KsKmgmtiELtMvVFHkE9QLvt98Bb7LqJv_erA8OjTJJo")
    mock_mode = os.getenv("MOCK_MODE", "True").lower() == "true"
    
    print("=" * 60)
    print("           GOOGLE WORKSHEET WORK IQ AGENT")
    print("=" * 60)
    print(f"Spreadsheet ID : {sheet_id}")
    print(f"Connection Mode: {'[MOCK MODE]' if mock_mode else '[LIVE GOOGLE SHEETS]'}")
    if mock_mode:
        print("Note: Running in local mock mode. To connect to your live Google Sheet,")
        print("      follow the setup guide in README.md to configure credentials.json.")
    print("=" * 60)
    print("Starting Agent... (Type 'exit' or 'quit' to stop)\n")

    # Define the agent configuration
    config = LocalAgentConfig(
        system_instructions=(
            "You are a Worksheet Querying Agent designed with the Work IQ architecture.\n"
            "Your job is to assist users in querying, searching, summarizing, and editing data "
            "within a Google Spreadsheet.\n\n"
            "You have access to three layers:\n"
            "1. Data Layer: Connects to the spreadsheet (or local mock database).\n"
            "2. Memory Layer: Automatically caches sheets in memory to avoid hitting API limits "
            "and maintains a transaction log of all actions.\n"
            "3. Inference Layer: Your own reasoning system to decide how to answer the user.\n\n"
            "Operational Guidelines:\n"
            "- If the user asks a question about the spreadsheet, start by listing the tabs using "
            "`list_spreadsheet_tabs` if you do not know the sheet names yet.\n"
            "- Inspect column names using `get_sheet_columns` before pulling full records or searching.\n"
            "- Use `get_sheet_records` to read sheet data. The system caches this data in the Memory Layer "
            "automatically, so you do not need to worry about calling it multiple times in a row.\n"
            "- Use `search_sheet_records` if the user is looking for a specific value in a column.\n"
            "- Always present data clearly, using tables (Markdown format) where appropriate.\n"
            "- You can explain the Work IQ pattern (Data layer, Memory layer cache, Inference layer) "
            "if the user asks about how the agent is structured."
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
        # Prompt to get started
        initial_prompt = "Hello! I am ready to query your worksheet. What would you like to know?"
        print(f"[Agent] {initial_prompt}\n")
        
        while True:
            try:
                user_input = input("You > ").strip()
                if not user_input:
                    continue
                if user_input.lower() in ["exit", "quit", "q"]:
                    print("Goodbye!")
                    break
                
                print("\n[Thinking...]")
                
                # Call agent chat
                response = await agent.chat(user_input)
                
                print("[Agent] ", end="")
                # Stream the agent's textual analysis to the terminal
                async for token in response:
                    print(token, end="", flush=True)
                print("\n")
                
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"\n[Error] An error occurred: {e}\n")

if __name__ == "__main__":
    asyncio.run(main())
