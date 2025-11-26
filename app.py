import dash
from dash import dcc, html, dash_table, callback_context, ALL, MATCH
from dash.dependencies import Input, Output, State
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import duckdb

# --- 1. DADOS (Carregados do DuckDB) ---
MONTHS_ORDER = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

def load_data():
    con = duckdb.connect('financeiro.duckdb', read_only=True)
    
    # Raw Data
    df_raw = con.execute("SELECT * FROM transacoes").fetchdf()
    
    # Monthly Data Aggregation
    # Pivot to get columns back for monthly analysis if needed, or just aggregate
    # We need 'dizimo', 'receitaTotal', 'despesaTotal' per month
    
    # Calculate Receita Total per Month
    receita_sql = """
        SELECT Mes, SUM(Valor) as receitaTotal
        FROM transacoes
        WHERE Tipo = 'Receita'
        GROUP BY Mes
    """
    df_receita = con.execute(receita_sql).fetchdf()
    
    # Calculate Despesa Total per Month
    despesa_sql = """
        SELECT Mes, SUM(Valor) as despesaTotal
        FROM transacoes
        WHERE Tipo = 'Despesa'
        GROUP BY Mes
    """
    df_despesa = con.execute(despesa_sql).fetchdf()
    
    # Calculate Dizimo per Month (Assuming 'DÍZIMOS' is in the Item name)
    dizimo_sql = """
        SELECT Mes, SUM(Valor) as dizimo
        FROM transacoes
        WHERE Item LIKE '%DÍZIMO%' OR Item LIKE '%DIZIMO%'
        GROUP BY Mes
    """
    df_dizimo = con.execute(dizimo_sql).fetchdf()
    
    con.close()
    
    # Merge everything into monthly_data
    
    # Create base DF with all months
    df_monthly = pd.DataFrame({'Mes': MONTHS_ORDER})
    
    if not df_receita.empty:
        df_monthly = df_monthly.merge(df_receita, on='Mes', how='left').fillna(0)
    else:
        df_monthly['receitaTotal'] = 0
        
    if not df_despesa.empty:
        df_monthly = df_monthly.merge(df_despesa, on='Mes', how='left').fillna(0)
    else:
        df_monthly['despesaTotal'] = 0
        
    if not df_dizimo.empty:
        df_monthly = df_monthly.merge(df_dizimo, on='Mes', how='left').fillna(0)
    else:
        df_monthly['dizimo'] = 0
        
    # Sort by month index
    df_monthly['MonthIdx'] = df_monthly['Mes'].apply(lambda x: MONTHS_ORDER.index(x))
    df_monthly = df_monthly.sort_values('MonthIdx')
    
    return df_raw, df_monthly

df_raw, df_monthly = load_data()

# --- 2. CONFIGURAÇÕES VISUAIS ---
COLORS = {
    'primary': '#1a3c5e', 'secondary': '#d97706', 'green': '#059669',
    'red': '#dc2626', 'bg': '#f3f4f6', 'white': '#ffffff', 'text': '#1f2937'
}

# --- 3. CÁLCULOS ---
def format_currency(val): return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

total_receitas = df_raw[df_raw['Tipo'] == 'Receita']['Valor'].sum()
total_despesas = df_raw[df_raw['Tipo'] == 'Despesa']['Valor'].sum()
saldo = total_receitas - total_despesas

# PMC Calculations
df_despesas = df_raw[df_raw['Tipo'] == 'Despesa']
total_pastoral = df_despesas[df_despesas['Categoria'] == 'Pastoral']['Valor'].sum()
total_operacional = df_despesas[df_despesas['Categoria'] == 'Operacional']['Valor'].sum()
total_base_pmc = total_pastoral + total_operacional
valor_50_pct = total_base_pmc * 0.5
valor_pmc_final = min(valor_50_pct, 10000)

df_pmc_detalhe = df_despesas.groupby(['Categoria', 'Item'])['Valor'].sum().reset_index().sort_values(['Categoria', 'Valor'], ascending=[True, False])

dizimo_media = df_monthly['dizimo'].mean()
# Get last non-zero month for current stats
current_month_idx = df_monthly[df_monthly['receitaTotal'] > 0].index.max()
if pd.isna(current_month_idx):
    current_month_idx = 0
    
dizimo_atual = df_monthly.iloc[current_month_idx]['dizimo']
dizimo_anterior = df_monthly.iloc[current_month_idx-1]['dizimo'] if current_month_idx > 0 else 0

mom_var = ((dizimo_atual - dizimo_anterior) / dizimo_anterior) * 100 if dizimo_anterior > 0 else 0
ytd_var = 0 # Simplified for now

# --- 4. GRÁFICOS PLOTLY ---
def fig_receitas():
    # Group by Item for now as we don't have 'recorrencia' in the new ETL yet
    # We can infer or just show top items
    df = df_raw[df_raw['Tipo'] == 'Receita'].groupby('Item')['Valor'].sum().reset_index()
    fig = px.pie(df, values='Valor', names='Item', hole=0.4, color_discrete_sequence=px.colors.sequential.Blues_r)
    fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), showlegend=True, legend=dict(orientation="h"))
    return fig

def fig_despesas():
    df = df_raw[df_raw['Tipo'] == 'Despesa'].groupby('Item')['Valor'].sum().reset_index()
    # Show top 10 despesas to avoid clutter
    df = df.sort_values('Valor', ascending=False).head(10)
    fig = px.pie(df, values='Valor', names='Item', hole=0.4, color_discrete_sequence=px.colors.sequential.Reds_r)
    fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), showlegend=True, legend=dict(orientation="h"))
    return fig

def fig_barras():
    # Top Despesas Bar Chart
    df = df_raw[df_raw['Tipo'] == 'Despesa'].groupby('Item')['Valor'].sum().reset_index().sort_values('Valor', ascending=True).tail(10)
    fig = px.bar(df, x='Valor', y='Item', orientation='h', text_auto='.2s', color_discrete_sequence=[COLORS['red']])
    fig.update_layout(showlegend=False, margin=dict(t=10, b=10, l=10, r=10), xaxis_title=None, yaxis_title=None)
    return fig

def fig_dizimo():
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_monthly['Mes'], y=df_monthly['dizimo'], fill='tozeroy', mode='lines+markers', line=dict(color=COLORS['primary'], width=3), name='Dízimo'))
    fig.add_trace(go.Scatter(x=df_monthly['Mes'], y=[dizimo_media]*12, mode='lines', line=dict(color='gray', width=2, dash='dot'), name='Média'))
    fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), legend=dict(orientation="h", y=1.1))
    return fig

def fig_resultado():
    df_monthly['saldo'] = df_monthly['receitaTotal'] - df_monthly['despesaTotal']
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df_monthly['Mes'], y=df_monthly['saldo'], name='Saldo', marker_color=COLORS['primary']))
    fig.add_trace(go.Scatter(x=df_monthly['Mes'], y=df_monthly['receitaTotal'], mode='lines+markers', name='Receita', line=dict(color=COLORS['green'])))
    fig.add_trace(go.Scatter(x=df_monthly['Mes'], y=df_monthly['despesaTotal'], mode='lines+markers', name='Despesa', line=dict(color=COLORS['red'])))
    fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), legend=dict(orientation="h", y=1.1))
    return fig

# --- 5. APP E LAYOUT CSS EMBUTIDO ---
app = dash.Dash(__name__, suppress_callback_exceptions=True)
server = app.server # Expose server for Gunicorn/Render deployment

# CSS Inline
app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>Relatório Financeiro IP Fonte</title>
        {%favicon%}
        {%css%}
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f3f4f6; margin: 0; padding: 0; color: #1f2937; }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            .header { background: white; padding: 15px 0; border-bottom: 1px solid #e5e7eb; margin-bottom: 30px; box-shadow: 0 1px 2px rgba(0,0,0,0.05); }
            .header-content { max-width: 1200px; margin: 0 auto; display: flex; align-items: center; padding: 0 20px; gap: 15px; justify-content: space-between; }
            .logo-area { display: flex; align-items: center; gap: 15px; }
            .logo { height: 50px; }
            .title { font-size: 14px; font-weight: 600; color: #6b7280; text-transform: uppercase; letter-spacing: 0.05em; }
            
            .row { display: flex; flex-wrap: wrap; margin: -10px; }
            .col { flex: 1; padding: 10px; min-width: 300px; }
            .col-3 { flex: 0 0 25%; padding: 10px; }
            .col-4 { flex: 0 0 33.333%; padding: 10px; }
            .col-8 { flex: 0 0 66.666%; padding: 10px; }
            .col-9 { flex: 0 0 75%; padding: 10px; }
            .col-12 { flex: 0 0 100%; padding: 10px; }
            
            @media (max-width: 768px) { .col, .col-3, .col-4, .col-8, .col-9 { flex: 0 0 100%; } }

            .card { background: white; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); border: 1px solid #e5e7eb; }
            .card-title { font-size: 12px; font-weight: 700; color: #6b7280; text-transform: uppercase; margin-bottom: 10px; display: block; }
            
            .kpi-val { font-size: 28px; font-weight: 700; margin: 5px 0; }
            .text-green { color: #059669; }
            .text-red { color: #dc2626; }
            .text-blue { color: #1a3c5e; }
            .sub-text { font-size: 13px; color: #6b7280; }
            
            .tabs-container { margin-bottom: 20px; }
            .custom-tab { padding: 10px 20px; cursor: pointer; background: white; border: none; border-bottom: 2px solid transparent; font-weight: 600; color: #6b7280; }
            .custom-tab--selected { border-bottom: 2px solid #1a3c5e; color: #1a3c5e; }
            
            .login-container { max-width: 400px; margin: 100px auto; padding: 40px; background: white; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); text-align: center; }
            .login-input { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ddd; border-radius: 4px; }
            .login-btn { width: 100%; padding: 10px; background: #1a3c5e; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
            .login-btn:hover { background: #15304b; }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

# Layout Principal
def serve_layout():
    return html.Div([
        dcc.Location(id='url', refresh=False),
        dcc.Store(id='auth-store', storage_type='session'),
        html.Div(id='page-content')
    ])

app.layout = serve_layout

# Login Page
login_layout = html.Div(className='login-container', children=[
    html.H2("Acesso Restrito"),
    html.P("Relatório Financeiro IP Fonte"),
    dcc.Input(id='password-input', type='password', placeholder='Senha de Acesso', className='login-input'),
    html.Button('Entrar', id='login-btn', className='login-btn'),
    html.Div(id='login-output', style={'color': 'red', 'marginTop': '10px'})
])

# Dashboard Layout
def dashboard_layout():
    return html.Div([
        html.Div(className='header', children=[
            html.Div(className='header-content', children=[
                html.Div(className='logo-area', children=[
                    # html.Img(src="/assets/logo.png", className="logo"), # Uncomment if logo exists
                    html.Span("Relatório Tesouraria 2025", className="title")
                ]),
                html.Button("Sair", id="logout-btn", style={'background': 'none', 'border': 'none', 'color': '#6b7280', 'cursor': 'pointer'})
            ])
        ]),
        
        html.Div(className='container', children=[
            dcc.Tabs(className="tabs-container", parent_className="tabs-container", children=[
                
                # ABA 1: DASHBOARD GERAL
                dcc.Tab(label='Dashboard Geral', className='custom-tab', selected_className='custom-tab--selected', children=[
                    html.Div([
                        # KPIs
                        html.Div(className='row', children=[
                            html.Div(className='col', children=[
                                html.Div(className='card', children=[
                                    html.Span("Total Receitas (Ano)", className='card-title'),
                                    html.Div(format_currency(total_receitas), className='kpi-val text-green'),
                                    html.Span("Acumulado", className='sub-text')
                                ])
                            ]),
                            html.Div(className='col', children=[
                                html.Div(className='card', children=[
                                    html.Span("Total Despesas (Ano)", className='card-title'),
                                    html.Div(format_currency(total_despesas), className='kpi-val text-red'),
                                    html.Span("Acumulado", className='sub-text')
                                ])
                            ]),
                            html.Div(className='col', children=[
                                html.Div(className='card', children=[
                                    html.Span("Saldo Atual", className='card-title'),
                                    html.Div(format_currency(saldo), className='kpi-val text-blue'),
                                    html.Span("Resultado do Período", className='sub-text')
                                ])
                            ]),
                        ]),
                        
                        # Gráficos Linha 1
                        html.Div(className='row', children=[
                            html.Div(className='col', children=[
                                html.Div(className='card', children=[
                                    html.Span("Composição Receitas", className='card-title'),
                                    dcc.Graph(figure=fig_receitas(), config={'displayModeBar': False}, style={'height': '300px'})
                                ])
                            ]),
                            html.Div(className='col', children=[
                                html.Div(className='card', children=[
                                    html.Span("Composição Despesas", className='card-title'),
                                    dcc.Graph(figure=fig_despesas(), config={'displayModeBar': False}, style={'height': '300px'})
                                ])
                            ]),
                        ]),

                        # Gráficos Linha 2
                        html.Div(className='row', children=[
                            html.Div(className='col-8', children=[
                                html.Div(className='card', children=[
                                    html.Span("Top Despesas", className='card-title'),
                                    dcc.Graph(figure=fig_barras(), config={'displayModeBar': False}, style={'height': '300px'})
                                ])
                            ]),
                            html.Div(className='col-4', children=[
                                html.Div(className='card', children=[
                                    html.Span("Resumo", className='card-title'),
                                    html.P("Visão geral das finanças da igreja para o ano de 2025.", className='sub-text'),
                                    html.P(f"Última atualização: {pd.Timestamp.now().strftime('%d/%m/%Y')}", className='sub-text')
                                ])
                            ]),
                        ])
                    ])
                ]),

                # ABA 2: ANÁLISE FINANCEIRA
                dcc.Tab(label='Análise Financeira', className='custom-tab', selected_className='custom-tab--selected', children=[
                    html.Div([
                        html.Div(className='row', children=[
                            html.Div(className='col-9', children=[
                                html.Div(className='card', children=[
                                    html.Span("Evolução dos Dízimos", className='card-title'),
                                    dcc.Graph(figure=fig_dizimo(), config={'displayModeBar': False}, style={'height': '300px'})
                                ])
                            ]),
                            html.Div(className='col-3', children=[
                                html.Div(className='card', style={'textAlign': 'center', 'height': '300px', 'display': 'flex', 'flexDirection': 'column', 'justifyContent': 'center'}, children=[
                                    html.Span("Indicadores Dízimo", className='card-title'),
                                    html.Div([
                                        html.Span("Média Mensal", className='sub-text'),
                                        html.Div(format_currency(dizimo_media), className='kpi-val text-blue'),
                                    ], style={'margin': '10px 0', 'background': '#f9fafb', 'padding': '10px', 'borderRadius': '8px'}),
                                    html.Div([
                                        html.Span("MoM", className='sub-text'),
                                        html.Div(f"{mom_var:+.1f}%", className='kpi-val', style={'fontSize': '20px', 'color': 'red' if mom_var < 0 else 'green'})
                                    ])
                                ])
                            ])
                        ]),
                        html.Div(className='row', children=[
                            html.Div(className='col-12', children=[
                                html.Div(className='card', children=[
                                    html.Span("Resultado Financeiro (Receita x Despesa x Saldo)", className='card-title'),
                                    dcc.Graph(figure=fig_resultado(), config={'displayModeBar': False}, style={'height': '400px'})
                                ])
                            ])
                        ])
                    ])
                ]),
                
                # ABA 3: RELATÓRIO PMC
                dcc.Tab(label='Relatório PMC', className='custom-tab', selected_className='custom-tab--selected', children=[
                    html.Div([
                        html.Div(className='row', children=[
                            html.Div(className='col-12', children=[
                                html.Div(className='card', children=[
                                    html.H3("Relatório para o Plano Missionário Cooperativo (PMC)", style={'color': COLORS['primary']}),
                                    html.P("Otimização financeira: O PMC cobre 50% dos gastos (Pastoral + Operacional) com limite de R$ 10.000,00.", className='sub-text'),
                                    html.Hr(),
                                    
                                    html.Div([
                                        html.Label("Selecione o Mês:", style={'fontWeight': 'bold', 'marginRight': '10px'}),
                                        dcc.Dropdown(
                                            id='pmc-month-dropdown',
                                            options=[{'label': m, 'value': m} for m in MONTHS_ORDER],
                                            value=MONTHS_ORDER[pd.Timestamp.now().month - 1] if pd.Timestamp.now().month <= 12 else 'Dez',
                                            clearable=False,
                                            style={'width': '200px', 'display': 'inline-block'}
                                        )
                                    ], style={'marginBottom': '20px', 'padding': '10px', 'backgroundColor': '#f9fafb', 'borderRadius': '4px'}),
                                    
                                    html.Div(id='pmc-report-content')
                                ])
                            ])
                        ])
                    ])
                ]),

                # ABA 4: TABELA
                dcc.Tab(label='Dados Detalhados', className='custom-tab', selected_className='custom-tab--selected', children=[
                    html.Div(className='card', style={'marginTop': '20px'}, children=[
                        dash_table.DataTable(
                            data=df_raw.sort_values('Valor', ascending=False).to_dict('records'),
                            columns=[{'name': i, 'id': i} for i in ['Item', 'Tipo', 'Mes', 'Valor']],
                            style_cell={'textAlign': 'left', 'fontFamily': 'sans-serif', 'padding': '10px'},
                            style_header={'backgroundColor': '#f9fafb', 'fontWeight': 'bold'},
                            style_as_list_view=True,
                            page_size=20,
                            filter_action="native",
                            sort_action="native"
                        )
                    ])
                ])
            ])
        ])
    ])

# Callbacks

# 1. Router: Decide qual layout mostrar
@app.callback(
    Output('page-content', 'children'),
    Input('auth-store', 'data'),
    Input('url', 'pathname')
)
def render_page(auth_data, pathname):
    is_authenticated = auth_data.get('is_authenticated', False) if auth_data else False
    
    if is_authenticated:
        return dashboard_layout()
    else:
        return login_layout

# 2. Login Callback
@app.callback(
    Output('auth-store', 'data', allow_duplicate=True),
    Output('login-output', 'children'),
    Input('login-btn', 'n_clicks'),
    State('password-input', 'value'),
    prevent_initial_call=True
)
def login(n_clicks, password):
    if not n_clicks:
        return dash.no_update, ""
        
    if password == 'ipb2025':
        return {'is_authenticated': True}, ""
    else:
        return dash.no_update, "Senha incorreta."

# 3. Logout Callback
@app.callback(
    Output('auth-store', 'data', allow_duplicate=True),
    Input('logout-btn', 'n_clicks'),
    prevent_initial_call=True
)
def logout(n_clicks):
    if not n_clicks:
        return dash.no_update
    return {'is_authenticated': False}

# 4. PMC Report Callback
@app.callback(
    Output('pmc-report-content', 'children'),
    Input('pmc-month-dropdown', 'value')
)
def update_pmc_report(selected_month):
    if not selected_month:
        return html.Div("Selecione um mês.")
        
    # Filter data for the selected month
    # We need to join with transacoes again or filter df_raw if it has 'Mes'
    # df_raw has 'Mes' column
    
    df_month = df_raw[(df_raw['Mes'] == selected_month) & (df_raw['Tipo'] == 'Despesa')]
    
    if df_month.empty:
        return html.Div(f"Sem dados de despesas para {selected_month}.")
        
    # Calculate totals
    # Ensure Categoria exists (it should from ETL)
    if 'Categoria' not in df_month.columns:
        # Fallback if ETL didn't run or column missing
        total_pastoral = 0
        total_operacional = df_month['Valor'].sum()
    else:
        total_pastoral = df_month[df_month['Categoria'] == 'Pastoral']['Valor'].sum()
        total_operacional = df_month[df_month['Categoria'] == 'Operacional']['Valor'].sum()
        
    total_base_pmc = total_pastoral + total_operacional
    valor_50_pct = total_base_pmc * 0.5
    valor_pmc_final = min(valor_50_pct, 10000)
    
    df_detalhe = df_month.groupby(['Categoria', 'Item'])['Valor'].sum().reset_index().sort_values(['Categoria', 'Valor'], ascending=[True, False])
    
    return html.Div([
        # KPIs
        html.Div(className='row', children=[
            # Pastoral
            html.Div(className='col', children=[
                html.Span("Despesas Pastorais", className='card-title'),
                html.Div(format_currency(total_pastoral), className='kpi-val text-red'),
                html.Span("Grande valor", className='sub-text')
            ]),
            # Operacional
            html.Div(className='col', children=[
                html.Span("Despesas Operacionais", className='card-title'),
                html.Div(format_currency(total_operacional), className='kpi-val text-red'),
                html.Span("Demais despesas", className='sub-text')
            ]),
            # Total
            html.Div(className='col', children=[
                html.Span("Total Base PMC", className='card-title'),
                html.Div(format_currency(total_base_pmc), className='kpi-val text-blue'),
                html.Span("Pastoral + Operacional", className='sub-text')
            ]),
        ]),
        
        html.Br(),
        
        # Calculation Result
        html.Div(style={'backgroundColor': '#f0fdf4', 'padding': '20px', 'borderRadius': '8px', 'border': '1px solid #bbf7d0'}, children=[
            html.Span(f"Valor a Receber em {selected_month} (Estimado)", className='card-title', style={'color': '#166534'}),
            html.Div(format_currency(valor_pmc_final), className='kpi-val', style={'color': '#166534', 'fontSize': '36px'}),
            html.Span(f"Cálculo: 50% de {format_currency(total_base_pmc)} = {format_currency(valor_50_pct)} (Limitado a R$ 10.000,00)", className='sub-text', style={'color': '#166534'})
        ]),

        html.Br(),
        html.Span(f"Detalhamento por Categoria ({selected_month})", className='card-title'),
        dash_table.DataTable(
            data=df_detalhe.to_dict('records'),
            columns=[{'name': 'Categoria', 'id': 'Categoria'}, {'name': 'Item', 'id': 'Item'}, {'name': 'Valor Total', 'id': 'Valor', 'type': 'numeric', 'format': {'specifier': '$,.2f'}}],
            style_cell={'textAlign': 'left', 'fontFamily': 'sans-serif', 'padding': '10px'},
            style_header={'backgroundColor': '#f9fafb', 'fontWeight': 'bold'},
            style_as_list_view=True
        )
    ])

if __name__ == '__main__':
    # host='0.0.0.0' permite acesso externo na rede local
    app.run(debug=True, host='0.0.0.0')
