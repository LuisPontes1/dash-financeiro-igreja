# Guia de Deploy - Dashboard Financeiro IP Fonte

Este guia explica como colocar o dashboard online, acessível via internet, com proteção por senha.

## 1. Por que não GitHub Pages?
O GitHub Pages hospeda apenas sites **estáticos** (HTML/CSS). O nosso dashboard é uma aplicação **dinâmica** em Python (precisa calcular dados, filtrar relatórios, processar login). Por isso, precisamos de um servidor de aplicação.

**Solução:** Usaremos o **Render.com** (Plano Gratuito) para rodar o Python, e integraremos com o seu domínio `ipfonte.org`.

---

## 2. Preparação dos Arquivos (Já realizado)
Os seguintes arquivos de configuração já foram criados na pasta:
- `requirements.txt`: Lista as bibliotecas necessárias (Dash, Pandas, Gunicorn, etc).
- `Procfile`: Comando para iniciar o servidor na nuvem (`web: gunicorn app:server`).
- `app.py`: O código da aplicação (já configurado com `server = app.server`).

---

## 3. Passo a Passo no Render.com

1.  Crie uma conta em [render.com](https://render.com/).
2.  No painel, clique em **New +** e selecione **Web Service**.
3.  Conecte sua conta do GitHub e selecione o repositório `site igreja` (ou onde você subiu este código).
4.  Configure:
    - **Name:** `dashboard-ipfonte` (ou outro nome)
    - **Region:** Ohio (US East) ou a mais próxima.
    - **Branch:** `main` (ou a branch onde está o código).
    - **Root Directory:** `Dashboard_Financeiro` (Importante: se o código estiver dentro desta pasta no repo).
    - **Runtime:** `Python 3`.
    - **Build Command:** `pip install -r requirements.txt`
    - **Start Command:** `gunicorn app:server`
5.  Clique em **Create Web Service**.
6.  Aguarde o deploy. O Render vai gerar uma URL temporária (ex: `dashboard-ipfonte.onrender.com`). Teste o acesso e a senha (`ipb2025`).

---

## 4. Configurando o Domínio (ipfonte.org)

Você tem duas opções para usar seu domínio.

### Opção A: Subdomínio (Recomendado - Mais Profissional)
O endereço final será algo como: **`relatorio.ipfonte.org`**

1.  Acesse o painel de controle onde você comprou o domínio `ipfonte.org` (Registro.br, GoDaddy, HostGator, etc).
2.  Vá na área de **Gerenciamento de DNS**.
3.  Crie um novo registro do tipo **CNAME**:
    - **Nome/Entrada:** `relatorio`
    - **Destino/Valor:** `dashboard-ipfonte.onrender.com` (a URL que o Render gerou).
4.  No painel do **Render**, vá na aba **Settings** do seu serviço > **Custom Domains** e adicione `relatorio.ipfonte.org`. O Render vai gerar o certificado SSL (HTTPS) automaticamente.

### Opção B: Subdiretório (Gambiarra com Iframe)
Se você faz questão absoluta do endereço **`ipfonte.org/tesouraria/relatorio`** e o site principal está no GitHub Pages:

1.  Faça o deploy no Render normalmente (passo 3).
2.  No repositório do seu site principal (`site igreja`), crie a pasta `tesouraria/relatorio`.
3.  Dentro dela, crie um arquivo `index.html` com o seguinte conteúdo:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Relatório Financeiro</title>
    <style>
        body, html { margin: 0; padding: 0; height: 100%; overflow: hidden; }
        iframe { width: 100%; height: 100%; border: none; }
    </style>
</head>
<body>
    <iframe src="https://dashboard-ipfonte.onrender.com"></iframe>
</body>
</html>
```

*Nota: A Opção A é tecnicamente superior, pois evita problemas de rolagem e visualização em celular que o iframe pode causar.*

## 5. Atualização de Dados
Como o banco de dados `financeiro.duckdb` é um arquivo local:
- Para atualizar os dados no site, você deve rodar o `etl.py` no seu computador, gerar o novo `financeiro.duckdb` e fazer um **Commit/Push** para o GitHub. O Render detectará a mudança e atualizará o site automaticamente.

