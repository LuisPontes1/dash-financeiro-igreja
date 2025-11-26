# Dashboard Financeiro IP Fonte

Este projeto é um dashboard financeiro desenvolvido em Python usando Dash, Plotly e DuckDB.

## Funcionalidades

- **Dashboard Geral**: Visão geral de receitas, despesas e saldo.
- **Análise Financeira**: Detalhamento de dízimos e indicadores.
- **Relatório PMC**: Aba específica para o Plano Missionário Cooperativo.
- **Dados Detalhados**: Tabela com todos os lançamentos.
- **Login**: Acesso restrito com senha.

## Como Rodar

1. **Pré-requisitos**:
   - Python 3.12+
   - `uv` (gerenciador de pacotes)

2. **Instalação**:
   ```bash
   # Na pasta do projeto
   uv venv .venv
   .venv\Scripts\activate
   uv pip install -r requirements.txt
   # Ou instale manualmente: openpyxl duckdb dash plotly pandas
   ```

3. **Processamento de Dados (ETL)**:
   Sempre que receber um novo arquivo `relatorio_fonte_2025.xlsx`, execute:
   ```bash
   python etl.py
   ```
   Isso atualizará o banco de dados `financeiro.duckdb`.

4. **Executar o Dashboard**:
   ```bash
   python app.py
   ```
   Acesse no navegador: `http://127.0.0.1:8050/`

## Credenciais

- **Senha de Acesso**: `ipb2025`

## Estrutura de Arquivos

- `app.py`: Código principal do Dashboard.
- `etl.py`: Script de processamento de dados (Excel -> DuckDB).
- `relatorio_fonte_2025.xlsx`: Arquivo de entrada (exemplo).
- `financeiro.duckdb`: Banco de dados local (gerado pelo ETL).
