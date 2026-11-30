import openpyxl

# Load the workbook
excel_file = r'C:\Users\lhilsge\OneDrive - Dairy Farmers of America, Inc\POD Extractor Project\Load Tracking Sheet.xlsb'
wb = openpyxl.load_workbook(excel_file)

# Iterate through all sheets
for sheet in wb.sheetnames:
    ws = wb[sheet]
    # Delete rows starting from row 3 onwards
    # Get the maximum row and delete from row 3 to the end
    max_row = ws.max_row
    if max_row >= 3:
        ws.delete_rows(3, max_row - 2)

# Save the workbook
wb.save(excel_file)
print(f"Cleared rows 3 and onward from {excel_file}")
