# Wallapop Product Exporter

A robust and efficient Python script designed to extract a user's catalog of products (specifically filtered for car parts - `CARPARTS`) from Wallapop and export them into a structured, Excel-ready CSV file.

## Key Features

- **Dynamic Pagination**: Automatically iterates through the catalog using Wallapop's dynamic pagination system via the `since` token derived from `meta.next` in each response.
- **Smart Checkpoint & Resume System**: Wallapop's Bearer authorization tokens have a very short lifetime (**exactly 5 minutes**). This script automatically saves a local `checkpoint.json` file. If the token expires mid-process, you can simply update the token in `.env` and run the script again. It will detect the checkpoint, open the CSV in append mode, and resume downloading exactly where it stopped.
- **Excel Compatibility**: Exports to `productos_wallapop.csv` with a semicolon `;` delimiter and `utf-8-sig` encoding, ensuring Spanish accents and special characters (like `ñ`) display flawlessly in Microsoft Excel.
- **Robust Error Handling**:
  - Automatically handles expired tokens (HTTP 401) with clean guidance.
  - Catches locked-file access errors (HTTP 202/PermissionError) if you have the CSV file open in Excel during extraction, showing a clear warning in Spanish to close the file.
- **Rate-Limit Friendly**: Incorporates a built-in 2.0-second delay between requests to protect your account and avoid IP bans.

---

## Project Structure

```text
gettinProductsWallapop/
├── .env                  # Configuration & API Headers (git-ignored)
├── .gitignore            # Git exclusion rules
├── checkpoint.json       # Auto-saved extraction state (git-ignored)
├── productos_wallapop.csv # Generated output data (git-ignored)
├── requirements.txt      # Python dependencies
├── README.md             # This documentation
└── wallapop_exporter.py  # Main Python execution script
```

---

## Installation & Setup

### 1. Clone or copy this directory
Ensure you are in the project folder `gettinProductsWallapop`.

### 2. Install dependencies
Install the required packages using pip:
```bash
pip install -r requirements.txt
```

### 3. Configure the environment (`.env`)
Create/edit the `.env` file in the same directory and set your browser's active session parameters. 
> **Important**: Never commit your `.env` file to a public repository (it is automatically ignored by `.gitignore`).

Example `.env` configuration:
```env
WALLAPOP_TOKEN=Bearer eyJhbGciOiJSUzI1...
WALLAPOP_USER_AGENT=Mozilla/5.0...
WALLAPOP_DEVICE_ID=5965c157-...
WALLAPOP_APP_VERSION=821540
WALLAPOP_MPID=5250087915550849238
WALLAPOP_TRACKING_USER_ID=5250087915550849238
```

---

## Usage

Run the main exporter script:
```bash
python wallapop_exporter.py
```

### Resume Behavior:
- **First Run**: It creates `productos_wallapop.csv` with headings and starts from page 1.
- **If Interrupted (Token Expired / Network Error)**:
  1. Retrieve a new Bearer token from your browser inspector.
  2. Paste it in `.env` under `WALLAPOP_TOKEN` and save.
  3. Re-run the script (`python wallapop_exporter.py`). It will automatically resume from the last page!
- **Completed Runs**: Once the script reaches the end of your catalog, the `checkpoint.json` file is deleted automatically. The next run will start fresh from page 1.

---

## Extracted CSV Columns
The exported `productos_wallapop.csv` file contains the following fields:
1. **ID**: Unique identifier of the product.
2. **Título**: Product title.
3. **Precio**: Formatted price (e.g. `47.0 EUR`).
4. **Descripción**: Product description.
5. **URL de Detalle**: Full web link to the product on Wallapop (`https://es.wallapop.com/item/{slug}`).
6. **URL de Imagen**: Direct link to the highest resolution image available.
