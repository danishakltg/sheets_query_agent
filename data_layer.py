import os
import json
from typing import List, Dict, Any, Optional
import gspread
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
MOCK_MODE = os.getenv("MOCK_MODE", "True").lower() == "true"
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID", "1KsKmgmtiELtMvVFHkE9QLvt98Bb7LqJv_erA8OjTJJo")
CREDENTIALS_PATH = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")

# Rich Mock Database representing sample spreadsheet data
MOCK_SHEETS = {
    "Sheet1": [
        {"ID": "1001", "Name": "Wireless Mouse", "Category": "Electronics", "Price": "29.99", "Stock": "150", "Status": "In Stock"},
        {"ID": "1002", "Name": "Mechanical Keyboard", "Category": "Electronics", "Price": "89.99", "Stock": "45", "Status": "In Stock"},
        {"ID": "1003", "Name": "Ergonomic Chair", "Category": "Furniture", "Price": "199.99", "Stock": "12", "Status": "Low Stock"},
        {"ID": "1004", "Name": "LED Desk Lamp", "Category": "Electronics", "Price": "34.50", "Stock": "80", "Status": "In Stock"},
        {"ID": "1005", "Name": "Notebook Journal", "Category": "Stationery", "Price": "12.99", "Stock": "200", "Status": "In Stock"},
        {"ID": "1006", "Name": "Gel Pen Set", "Category": "Stationery", "Price": "8.50", "Stock": "0", "Status": "Out of Stock"},
        {"ID": "1007", "Name": "Standing Desk", "Category": "Furniture", "Price": "350.00", "Stock": "5", "Status": "Low Stock"}
    ],
    "Sales": [
        {"Order ID": "SO-001", "Date": "2026-07-01", "Customer ID": "C-201", "Product ID": "1001", "Quantity": "2", "Total": "59.98"},
        {"Order ID": "SO-002", "Date": "2026-07-02", "Customer ID": "C-202", "Product ID": "1003", "Quantity": "1", "Total": "199.99"},
        {"Order ID": "SO-003", "Date": "2026-07-05", "Customer ID": "C-203", "Product ID": "1005", "Quantity": "5", "Total": "64.95"},
        {"Order ID": "SO-004", "Date": "2026-07-07", "Customer ID": "C-201", "Product ID": "1002", "Quantity": "1", "Total": "89.99"},
        {"Order ID": "SO-005", "Date": "2026-07-08", "Customer ID": "C-204", "Product ID": "1006", "Quantity": "3", "Total": "25.50"}
    ]
}


class GoogleSheetsDataLayer:
    """
    Data Layer responsible for all operations on Google Sheets.
    Supports gspread authentication and fallback to a local mock database.
    """
    def __init__(self):
        self.gc = None
        self.sh = None
        self.is_mock = MOCK_MODE
        
        if not self.is_mock:
            self._init_google_sheets()
            
    def _init_google_sheets(self):
        """Initializes the gspread client with service account credentials."""
        try:
            if not os.path.exists(CREDENTIALS_PATH):
                print(f"[Data Layer Warning] Credentials file not found at {CREDENTIALS_PATH}. Falling back to MOCK mode.")
                self.is_mock = True
                return
                
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
            creds = Credentials.from_service_account_file(CREDENTIALS_PATH, scopes=scopes)
            self.gc = gspread.authorize(creds)
            self.sh = self.gc.open_by_key(SPREADSHEET_ID)
            print(f"[Data Layer] Successfully connected to live Google Sheet: '{self.sh.title}'")
        except Exception as e:
            print(f"[Data Layer Error] Failed to initialize Google Sheets client: {e}. Falling back to MOCK mode.")
            self.is_mock = True

    def get_sheet_names(self) -> List[str]:
        """Returns a list of all worksheet names (tabs) in the spreadsheet."""
        if self.is_mock:
            print("[Data Layer] [MOCK] Retrieving sheet names.")
            return list(MOCK_SHEETS.keys())
        
        try:
            worksheets = self.sh.worksheets()
            return [ws.title for ws in worksheets]
        except Exception as e:
            print(f"[Data Layer Error] Failed to retrieve sheet names: {e}")
            return []

    def get_sheet_schema(self, sheet_name: str) -> List[str]:
        """Returns the header columns of the specified worksheet."""
        if self.is_mock:
            print(f"[Data Layer] [MOCK] Retrieving headers for sheet '{sheet_name}'.")
            if sheet_name in MOCK_SHEETS:
                return list(MOCK_SHEETS[sheet_name][0].keys())
            return []
            
        try:
            ws = self.sh.worksheet(sheet_name)
            # Fetch the first row to get headers
            headers = ws.row_values(1)
            return headers
        except Exception as e:
            print(f"[Data Layer Error] Failed to retrieve schema for sheet '{sheet_name}': {e}")
            return []

    def get_sheet_data(self, sheet_name: str) -> List[Dict[str, Any]]:
        """Returns all rows in the sheet as a list of dictionaries mapping header -> value."""
        if self.is_mock:
            print(f"[Data Layer] [MOCK] Fetching all rows from sheet '{sheet_name}'.")
            return MOCK_SHEETS.get(sheet_name, [])
            
        try:
            ws = self.sh.worksheet(sheet_name)
            return ws.get_all_records()
        except Exception as e:
            print(f"[Data Layer Error] Failed to retrieve records from sheet '{sheet_name}': {e}")
            return []

    def search_sheet_rows(self, sheet_name: str, filter_col: str, search_val: str) -> List[Dict[str, Any]]:
        """
        Filters and returns rows in a sheet matching a specific criteria.
        This provides a structured query mechanism.
        """
        if self.is_mock:
            print(f"[Data Layer] [MOCK] Searching sheet '{sheet_name}' where '{filter_col}' is '{search_val}'.")
            records = MOCK_SHEETS.get(sheet_name, [])
        else:
            records = self.get_sheet_data(sheet_name)
            
        filtered = []
        for r in records:
            # Case insensitive comparison for robustness
            val = str(r.get(filter_col, "")).lower()
            if search_val.lower() in val:
                filtered.append(r)
        return filtered

    def append_sheet_row(self, sheet_name: str, row_data: List[Any]) -> bool:
        """Appends a new row to the specified sheet."""
        if self.is_mock:
            print(f"[Data Layer] [MOCK] Appending row to sheet '{sheet_name}': {row_data}")
            headers = self.get_sheet_schema(sheet_name)
            new_record = {}
            for i, val in enumerate(row_data):
                if i < len(headers):
                    new_record[headers[i]] = str(val)
            if sheet_name not in MOCK_SHEETS:
                MOCK_SHEETS[sheet_name] = []
            MOCK_SHEETS[sheet_name].append(new_record)
            return True
            
        try:
            ws = self.sh.worksheet(sheet_name)
            ws.append_row(row_data)
            return True
        except Exception as e:
            print(f"[Data Layer Error] Failed to append row to sheet '{sheet_name}': {e}")
            return False


# Singleton helper functions to expose to the agent configuration
_data_layer = None

def get_data_layer():
    global _data_layer
    if _data_layer is None:
        _data_layer = GoogleSheetsDataLayer()
    return _data_layer


def query_sheet_tabs() -> List[str]:
    """Retrieves all sheet names / tabs available in the spreadsheet."""
    return get_data_layer().get_sheet_names()


def query_sheet_headers(sheet_name: str) -> List[str]:
    """Retrieves column headers (schema) for the specified sheet."""
    return get_data_layer().get_sheet_schema(sheet_name)


def query_sheet_all_data(sheet_name: str) -> List[Dict[str, Any]]:
    """Retrieves all row records for the specified sheet."""
    return get_data_layer().get_sheet_data(sheet_name)


def query_sheet_filter(sheet_name: str, column_name: str, search_value: str) -> List[Dict[str, Any]]:
    """Filters sheet records by matching a search value in a specific column."""
    return get_data_layer().search_sheet_rows(sheet_name, column_name, search_value)


def add_row_to_sheet(sheet_name: str, values: List[Any]) -> str:
    """Appends a new row of data to the sheet. Values should match the schema order."""
    success = get_data_layer().append_sheet_row(sheet_name, values)
    if success:
        return f"Successfully added row to sheet '{sheet_name}': {values}"
    else:
        return f"Failed to add row to sheet '{sheet_name}'"
