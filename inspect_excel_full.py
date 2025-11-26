import pandas as pd
pd.set_option('display.max_rows', None)
df = pd.read_excel('relatorio_fonte_2025.xlsx', header=None)
print(df.iloc[:, 0].tolist())
