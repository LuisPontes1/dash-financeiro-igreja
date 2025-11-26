import duckdb
con = duckdb.connect('financeiro.duckdb')
items = con.sql("SELECT DISTINCT Item FROM transacoes WHERE Tipo = 'Despesa'").fetchall()
for item in items:
    print(item[0])
con.close()
