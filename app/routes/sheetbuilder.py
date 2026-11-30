#Combines Sheets into one mass sheet
from flask import Blueprint, render_template, request
import pandas as pd
from sqlalchemy import URL, create_engine, text
import os

def toJDEDate(dt):
    return "1" + str(dt.year % 100) + str(dt.dayofyear)

def fromJDEDate(jde_date):
    s = pd.to_numeric(jde_date, errors='coerce')
    year = 1900 + int(s // 1000)
    day_of_year = int(s % 1000)
    return pd.Timestamp(year=year, month=1, day=1) + pd.Timedelta(days=day_of_year - 1) 

sheetbuilderbp = Blueprint('sheetbuilder', __name__, url_prefix='/sheetbuilder')

@sheetbuilderbp.route('/', methods=['GET', 'POST'])
def index():

    date = request.form.get('date', '').strip()
    today = pd.Timestamp.today()
    days_before = toJDEDate(pd.to_datetime(date))
    days_after = toJDEDate(today + pd.Timedelta(days=14))

    if request.method == 'POST':
        connection_string = (    
        "Driver={SQL Server};"
        "Server=DBDWDATA;"
        "Database=BIDW_DataLake;"
        )
        engine = create_engine(URL.create("mssql+pyodbc",query={"odbc_connect": connection_string}))

        #Filtering the DW down to
        #Orders within our date range
        #Order types that we actually need to look for PODs for
        #Companies that we actually need to look for PODs for
        #Orders that aren't CPU
        #Orders that actually exist in the system (not voided)
        query = text("""
            SELECT F4211.SDDOCO AS 'Order Number', F4211.SDLITM AS 'Item Number', F4211.SDDSC1 AS 'Description', F4211.SDUORG AS 'Quantity'
            FROM BIDW_DataLake.JDE.F4211 F4211
            WHERE (F4211.SDPPDJ>=:start_date AND F4211.SDPPDJ<=:end_date) AND (F4211.SDDCTO='SO' OR F4211.SDDCTO='SZ') AND (F4211.SDMCU IN ('         103', '         400', '         195', '         286')) AND F4211.SDROUT<>'PU' AND F4211.SDROUT<>'499' AND F4211.SDNXTR<>'999'
            ORDER BY F4211.SDDOCO
        """)
        df = pd.read_sql_query(query, con=engine, params={"start_date": days_before, "end_date": days_after})
        engine.dispose()

        # Do not dedupe df by Order Number because each order can contain many item rows

        # Read Excel file and create loadnumbers list from second column
        excel_file = 'C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\POD Extractor Project\\Load Tracking Sheet.xlsb'
        loadtrackingdf = pd.read_excel(excel_file)

        # If there is at least a second column, dedupe on it keeping the last occurrence
        if loadtrackingdf.shape[1] >= 3:
            third_col = loadtrackingdf.columns[2] 
            second_col = loadtrackingdf.columns[1]
            first_col = loadtrackingdf.columns[0]

            print(loadtrackingdf[first_col].astype(str).unique())

            #Filter out voided loads (where the third column is empty or NaN)
            mask = loadtrackingdf[third_col].notna()
            loadtrackingdf = loadtrackingdf[mask].copy()

            #Only keep one copy of actual order numbers
            loadtrackingdf = loadtrackingdf.drop_duplicates(subset=[second_col], keep='last').copy()

            # Normalize the order numbers the same way on both sides before comparing
            df_order_numbers = df['Order Number'].astype(int)
            load_order_numbers = loadtrackingdf[second_col].astype(int)

            #Create sheet that shows what orders are missing a load
            found_order_numbers = set(load_order_numbers.unique())
            mask = ~df_order_numbers.isin(found_order_numbers)
            missing_orders = df[mask].copy()

            missing_orders.to_excel(os.path.join('C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\POD Extractor Project\\',f'Missing Load Sheet.xlsx'), index=False)

            #Only keep loads whose associated order numbers are in the filtered JDE data
            valid_order_numbers = set(df_order_numbers.unique())
            mask = load_order_numbers.isin(valid_order_numbers)
            loadtrackingdf = loadtrackingdf[mask].copy()

            print(loadtrackingdf[first_col].astype(str).unique())

            #Filter out loads with 'K195' tendered (CPU)
            mask = loadtrackingdf[third_col].astype(str).str.strip().ne('K195')
            loadtrackingdf = loadtrackingdf[mask].copy()

            print(loadtrackingdf[first_col].astype(str).unique())

        else:
            return "The Excel file does not have at least three columns."

        loadtrackingdf.to_excel(os.path.join('C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\POD Extractor Project\\',f'Load Processing Sheet.xlsx'), index=False)

        
        # Create text files for each load with order quantities
        load_quantity_dir = 'C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\Lloyd Hilsgen\'s files - Downloaded Documents\\Quantities'
        
        if len(loadtrackingdf) > 0:
            first_col = loadtrackingdf.columns[0]
            second_col = loadtrackingdf.columns[1]
            
            for load_number in loadtrackingdf[first_col].unique():
                # Get all orders in this load
                orders_in_load = loadtrackingdf[loadtrackingdf[first_col] == load_number][second_col].tolist()
                
                # Create the filename
                filename = f"{load_number}.txt"
                filepath = os.path.join(load_quantity_dir, filename)
                
                # Write to file
                with open(filepath, 'w', encoding='utf-8') as f:
                    for order_num in orders_in_load:
                        f.write("Order Number: " + str(order_num) + "\n")  # Write the order number first
                        f.write("Item Number\tDescription\tQuantity\n")
                        # Find all item rows for this order in df
                        order_rows = df[df['Order Number'] == order_num]
                        for _, order_row in order_rows.iterrows():
                            item_number = order_row.get('Item Number', '')
                            description = order_row.get('Description', '')
                            quantity = order_row.get('Quantity', '')
                            f.write(f"{item_number}\t{description}\t{str(quantity).rstrip('.0')}\n")

        df.to_excel(os.path.join('C:\\Users\\lhilsge\\OneDrive - Dairy Farmers of America, Inc\\POD Extractor Project\\',f'Order Processing Sheet.xlsx'), index=False)

        return "Sheets combined successfully!"
    return render_template('sheetbuilder.html')