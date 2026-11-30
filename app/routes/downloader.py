from random import random

from flask import Blueprint, request, render_template, current_app
import requests
from requests.exceptions import RequestException
import os
import re
import urllib3
import dotenv
from io import BytesIO
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
import time
from bs4 import BeautifulSoup
import pandas as pd

# Load in environment variables from .env
dotenv.load_dotenv()

# %% [markdown]
# ## Session Setup

# %%
http = urllib3.PoolManager(cert_reqs='CERT_NONE')
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

bp = Blueprint('downloader', __name__, url_prefix='/downloader')


def request_with_retries(session, method, url, *, max_retries=4, timeout=30, delay=5, **kwargs):
    kwargs.setdefault('verify', False)
    kwargs.setdefault('timeout', timeout)
    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            response = session.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except RequestException as exc:
            last_error = exc
            if attempt >= max_retries:
                break
            current_app.logger.warning(
                "Request failed for %s (attempt %s/%s): %s",
                url,
                attempt,
                max_retries,
                exc,
            )
            time.sleep(delay * attempt + random() * 2)

    raise last_error


@bp.route('/', methods=['GET', 'POST'])
def index():
    base_url = "https://na-app.tms.e2open.com"
    login_url = f"{base_url}/security/login.do"
    message = ""
    ## When Button is pressed, get username and password from form and attempt to login
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            message = "Please provide username and password."
        else:
            session = requests.Session()
            session.verify = False
            session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })

            # ## Click Agree / Proceed

            # STEP 1: Get the "Agree and proceed" page
            resp = request_with_retries(session, 'GET', base_url, timeout=10)
            session.cookies.set('acceptedCoreCookies', 'True', domain=base_url)
            session.cookies.set('allowFunctionalCookies', 'False', domain=base_url)
            session.cookies.set('allowPerfAnalyticCookies', 'False', domain=base_url)
            session.cookies.set('LL_Lang', 'en_US', domain=base_url)
            session.cookies.set('Connection', 'keep-alive', domain=base_url)

            resp = request_with_retries(session, 'GET', login_url, timeout=10)
            soup = BeautifulSoup(resp.text, 'html.parser')

            # STEP 2: Handle the "Accept" form if it exists
            accept_form = soup.find('form', id='acceptForm')
            if accept_form:
                print("Intermediate 'Accept' page detected. Proceeding...")
                action = accept_form.get('action')  # This will be "/pages/accept"

                # Collect all hidden inputs (referer, strictly, functional, etc.)
                payload = {}
                for hidden in accept_form.find_all('input', type='hidden'):
                    payload[hidden.get('name')] = hidden.get('value', '')

                # Post to the accept URL to clear the gatekeeper page
                request_with_retries(session, 'POST', f"{base_url}{action}", data=payload, timeout=10)

                # Now get the login page again—it should now show the username/password fields
                resp = request_with_retries(session, 'GET', login_url, timeout=10)
                soup = BeautifulSoup(resp.text, 'html.parser')

            # ## Login

            # Use the session that already cleared the 'Accept' page
            login_url = "https://na-app.tms.e2open.com/security/login.do"

            session.headers.update({
                'Origin': 'https://na-app.tms.e2open.com',
                'Referer': 'https://na-app.tms.e2open.com/security/login.do',
                'Content-Type': 'application/x-www-form-urlencoded',
            })

            # Build the exact payload required by this specific form
            login_payload = {
                'loginPageAction': 'login',
                'lastAction': '',
                'SAML2failsafe': 'false',
                'SAML2initURL': '',
                'userID': username.strip(),
                'password': password.strip(),
                'rememberMe': 'true'
            }

            # Send the login POST request with retries, response is the HTML of the page after login attempt
            response = request_with_retries(session, 'POST', login_url, data=login_payload, timeout=30)

            # Check if we reached the 'View Messages' page shown in your screenshot
            if "View Messages" in response.text:

                # Read Excel file and create loadnumbers list from first column
                processing_sheet = 'C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\POD Extractor Project\\Load Processing Sheet.xlsx'
                processingdf = pd.read_excel(processing_sheet)
                processed_sheet = 'C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\POD Extractor Project\\Processed Loads.xlsx'
                processeddf = pd.read_excel(processed_sheet)
                prcloadnumbers = processeddf.iloc[:, 0].tolist()  # Get first column as list
                prcloadnumbers = [int(num) for num in prcloadnumbers]  # Convert to integers
                prcloadnumbers = list(set(prcloadnumbers))  # Remove duplicates
                loadnumbers = processingdf.iloc[:, 0].tolist()  # Get first column as list
                loadnumbers = [int(num) for num in loadnumbers]  # Convert to integers
                loadnumbers = list(set(loadnumbers))  # Remove duplicates
                loadnumbers = [num for num in loadnumbers if num not in prcloadnumbers]  # Remove already processed loads
                loadnumbers.sort() 
                prcloadnumbers = []

                message = f"Processing loads: {loadnumbers}<br>"

                # Begin searching for loads
                for load in loadnumbers:
                    time.sleep(random() * 25 + 5)  # Random sleep between 5 and 30 seconds
                    print(f"Getting session for load {load}")
                    try:
                        search = request_with_retries(
                            session,
                            'GET',
                            'https://na-app.tms.e2open.com/document/managedocumentupload.do?entityIDs=' + str(load) + '&entityType=1',
                            timeout=45,
                        )
                    except RequestException as exc:
                        current_app.logger.exception("Failed to fetch document list for load %s", load)
                        message += f"{load}: Search request failed: {exc}<br>"
                        continue

                    soup = BeautifulSoup(search.text, 'html.parser')

                    # Use a regex to ind doc IDs and docTypes"
                    id_pattern = re.compile(r'savedDocs\[\d+\]\.docID')
                    pattern = re.compile(r'savedDocs\[\d+\]\.docTypeID')

                    # Find all hidden inputs matching that name pattern
                    hidden_docs = soup.find_all("input", {"type": "hidden", "name": id_pattern})
                    hidden_doc_types = soup.find_all("input", {"type": "hidden", "name": pattern})

                    # Extract the values into a list
                    doc_ids = [doc.get("value") for doc in hidden_docs]
                    doc_type_ids = [doc.get("value") for doc in hidden_doc_types]

                    if(len(doc_ids)) == 0:
                        print(f"Found 0 Documents for load {load}")
                        message += f"{load}: Found 0 Documents<br>"

                    # Deletes any docs that don't have type 190 (POD)
                    for i in range(len(doc_type_ids) - 1, -1, -1):
                        if doc_type_ids[i] != "190":
                            print(doc_type_ids[i])
                            del doc_type_ids[i]
                            del doc_ids[i]
                    message += f"Found {len(doc_ids)} PODs for load {load}<br>"
                    POD_found = True
                    if(len(doc_ids)) == 0:
                        POD_found = False
                        doc_ids = [doc.get("value") for doc in hidden_docs]
                        message += f"Found {len(doc_ids)} Documents, saving as exception<br>"

                    for index in range(len(doc_ids)):
                        time.sleep(5)
                        try:
                            resp = request_with_retries(
                                session,
                                'GET',
                                'https://na-app.tms.e2open.com/downloadFile?fileID=' + str(doc_ids[index]) + '&docUpload=yes&entityID=' + str(load),
                                timeout=45,
                            )
                            reader = PdfReader(BytesIO(resp.content))

                            # Create a writer object
                            writer = PdfWriter()
                            for page in reader.pages:
                                writer.add_page(page)

                            # Write the PDF to the filesystem
                            download_dir = os.path.join(os.path.expanduser("~"), "OneDrive - Dairy Farmers of America, Inc", "Lloyd Hilsgen's files - Downloaded Documents", "PODs")
                            os.makedirs(download_dir, exist_ok=True)
                            if POD_found:
                                filename = os.path.join(download_dir, f"{os.environ['USERNAME']}_{load}_{index}.pdf")
                            else:
                                filename = os.path.join(download_dir, f"{os.environ['USERNAME']}_{load}_exception_{index}.pdf")
                            if(os.path.exists(filename)):
                                print(f"File {filename} already exists, skipping download.<br>")
                            else:
                                with open(filename, "wb") as f:
                                    writer.write(f)
                                print(f"Downloaded {filename}<br>")
                        except PdfReadError as exc:
                            current_app.logger.exception("PDF parse error for load %s, doc %s", load, doc_ids[index])
                            message += f"Failed to parse PDF for load {load}, doc {doc_ids[index]}: {exc}<br>"
                        except Exception as exc:
                            current_app.logger.exception("Unexpected error writing PDF for load %s, doc %s", load, doc_ids[index])
                            message += f"Unexpected error saving PDF for load {load}, doc {doc_ids[index]}: {exc}<br>"

                    try:
                        rows_to_add = processingdf[processingdf.iloc[:, 0] == load]
                        if not rows_to_add.empty:
                            processeddf = pd.concat([processeddf, rows_to_add], ignore_index=True)
                            processeddf.to_excel(processed_sheet, index=False)
                            print(f"Appended load {load} to processed sheet.<br>")
                    except Exception as exc:
                        current_app.logger.exception("Failed to append load %s to processed sheet: %s", load, exc)
                        message += f"Failed to append load {load} to processed sheet: {exc}<br>"

                message += "Completed processing all loads."
            else:
                message = "Login failed. Please check your credentials."

    return render_template('downloader.html', message=message)
