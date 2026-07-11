# Google Sheets Work IQ Agent

An AI assistant that queries Google Sheets data using the **Work IQ** design pattern (separating Data, Memory, and Inference layers) powered by the `google-antigravity` SDK.

## Setup Instructions

### 1. Install Dependencies
Ensure you have Python 3.8+ installed. Navigate to this directory and install the requirements:
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.template` to `.env` (already done by the setup script with standard mock values).
* To run in **Mock Mode**, leave `MOCK_MODE=True`.
* To run in **Live Google Sheets Mode**:
  1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
  2. Create a new Project or select an existing one.
  3. Enable the **Google Sheets API** and **Google Drive API**.
  4. Create a **Service Account** under "IAM & Admin" > "Service Accounts".
  5. Generate and download a new private key in **JSON** format. Save it as `credentials.json` in this directory.
  6. Open your Google Sheet in a web browser.
  7. Click the **Share** button and add the service account's email address (found in your `credentials.json`) as a **Viewer** or **Editor**.
  8. Update your `.env` file:
     ```env
     MOCK_MODE=False
     GOOGLE_APPLICATION_CREDENTIALS=credentials.json
     SPREADSHEET_ID=1KsKmgmtiELtMvVFHkE9QLvt98Bb7LqJv_erA8OjTJJo
     ```

### 3. Run the Agent
To start the interactive CLI:
```bash
python agent.py
```

## Architecture (Work IQ Pattern)
- **Data Layer (`data_layer.py`)**: Interacts directly with Google Sheets API (via `gspread`) or retrieves from the local CSV mock store.
- **Memory Layer (`memory_layer.py`)**: Manages session cache (to prevent API rate limits) and logs previous operations.
- **Inference Layer (`agent.py`)**: Defines system prompt, binds the tools from the Data and Memory layers, and manages the chat interaction.
