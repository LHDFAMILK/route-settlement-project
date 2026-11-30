# E2Open Downloader

A standalone executable web app to download POD documents from E2Open. No Python installation required for end users.

## For Developers - Building the Executable

1. Install dependencies:
   ```
   pip install flask requests beautifulsoup4 pypdf python-dotenv urllib3 pyinstaller
   ```

2. Build the executable:
   ```
   python compile.py
   ```

3. The executable `E2OpenDownloader.exe` will be created in the `dist/` folder.

## For End Users - Using the App

1. Run `E2OpenDownloader.exe` (double-click it).

2. Your default web browser will automatically open to `http://localhost:5000`.

3. Enter your E2Open username, password, and load numbers (space-separated).

4. Click "Download" to process and download the PDFs.

5. PDFs are saved to: `C:\Users\[YourUsername]\OneDrive - Dairy Farmers of America, Inc\Steven Reyes's files - Route Settlement Documents\`

## How It Works

- The executable bundles a complete Python environment and Flask web server
- When run, it starts a local web server on your machine
- The HTML interface is served locally, allowing secure web scraping
- All processing happens on your local machine
- No data is sent to external servers (except the E2Open website itself)

## Notes

- The app filters for POD documents (type 190) by default, falling back to all documents if none found
- Close the command window when done to stop the server
- If the browser doesn't open automatically, manually navigate to http://localhost:5000