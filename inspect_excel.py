import pandas as pd

try:
    # Read the Excel file
    # Reading all sheets to see what's inside
    xls = pd.ExcelFile('relatorio_fonte_2025.xlsx')
    print("Sheet names:", xls.sheet_names)

    for sheet_name in xls.sheet_names:
        print(f"\n--- Sheet: {sheet_name} ---")
        df = pd.read_excel(xls, sheet_name=sheet_name, nrows=5)
        print(df.columns.tolist())
        print(df.head())
        print(df.dtypes)

except Exception as e:
    print(f"Error reading Excel file: {e}")
