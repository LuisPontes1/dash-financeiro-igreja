import pandas as pd
import numpy as np
import duckdb

def process_excel(file_path):
    # Load the dataset, skipping the first row (Title)
    # Header is on the second row (index 1 in 0-based)
    df = pd.read_excel(file_path, header=1)
    
    # Rename columns for easier access
    # Based on inspection: 
    # Col 0 is the Category/Item
    # Cols 1-12 are Months
    # Col 13 is Total
    
    # Let's inspect the columns from the read
    print("Original Columns:", df.columns.tolist())
    
    # Map columns manually to be safe
    new_columns = [
        'Item', 'Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 
        'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez', 'Total'
    ]
    
    # Handle column mismatch
    if len(df.columns) > len(new_columns):
        # If more columns than expected, drop the extras or name them
        df = df.iloc[:, :len(new_columns)]
        df.columns = new_columns
    elif len(df.columns) == len(new_columns):
        df.columns = new_columns
    else:
        print(f"Unexpected column count: {len(df.columns)}")
        return

    # Identify sections (Receitas vs Despesas)
    # We'll iterate through rows to assign a 'Type' (Receita/Despesa)
    
    clean_rows = []
    current_type = None
    current_category = 'Geral'
    
    # Keywords to identify sections
    # Adjust these based on the actual file content if needed
    
    for index, row in df.iterrows():
        item = str(row['Item']).strip()
        
        if pd.isna(row['Item']) or item == 'nan':
            continue
            
        # Detect Section Headers
        if 'RECEITAS' in item.upper():
            current_type = 'Receita'
            current_category = 'Receitas'
            continue # Skip the header row itself
        elif 'DESPESAS' in item.upper() and 'PASTORAIS' not in item.upper() and 'TOTAL' not in item.upper():
            current_type = 'Despesa'
            current_category = 'Operacional' # Default category for Despesas
            continue # Skip the header row itself
        elif 'DESPESAS PASTORAIS' in item.upper():
            current_category = 'Pastoral'
            continue
        elif 'TOTAL DAS DESPESAS COM PASTOR' in item.upper():
            current_category = 'Operacional' # Switch back to Operacional after Pastoral block
            continue
        elif 'SALDO' in item.upper() or 'TOTAL' in item.upper():
            # These are summary rows, we might want to skip them for the raw data
            # and calculate them ourselves, or keep them tagged.
            # For now, let's skip them to avoid double counting in dashboards
            continue
            
        # If we are in a valid section and have an item name
        if current_type and item:
            # Create a record
            record = row.to_dict()
            record['Tipo'] = current_type
            record['Categoria'] = current_category
            clean_rows.append(record)

    processed_df = pd.DataFrame(clean_rows)
    
    # Melt the dataframe to have a long format: Item, Tipo, Categoria, Mes, Valor
    id_vars = ['Item', 'Tipo', 'Categoria', 'Total']
    value_vars = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
    
    melted_df = processed_df.melt(id_vars=id_vars, value_vars=value_vars, var_name='Mes', value_name='Valor')
    
    # Clean numeric values
    melted_df['Valor'] = pd.to_numeric(melted_df['Valor'], errors='coerce').fillna(0)
    
    # Save to Parquet using DuckDB
    con = duckdb.connect('financeiro.duckdb')
    con.execute("CREATE OR REPLACE TABLE transacoes AS SELECT * FROM melted_df")
    
    # Also save a summary view for quick access
    print("Data processed and saved to financeiro.duckdb")
    print(melted_df.head())
    
    # Verify totals
    total_receita = melted_df[melted_df['Tipo'] == 'Receita']['Valor'].sum()
    total_despesa = melted_df[melted_df['Tipo'] == 'Despesa']['Valor'].sum()
    
    print(f"Total Receita Processada: {total_receita}")
    print(f"Total Despesa Processada: {total_despesa}")
    
    con.close()

if __name__ == "__main__":
    process_excel('relatorio_fonte_2025.xlsx')
