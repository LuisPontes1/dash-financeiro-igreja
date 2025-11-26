# Plano de Deploy: Dashboard + Site da Igreja

Como você quer o endereço `ipfonte.org/tesouraria/relatorio` e já tem o domínio, faremos uma **Integração Híbrida**.

## O Problema
- **GitHub Pages (ipfonte.org):** Só aceita sites estáticos (HTML). Não roda Python.
- **Dashboard:** É um sistema Python (dinâmico). Precisa de um servidor real.

## A Solução
1. **Hospedar o Dashboard** no **Render.com** (Gratuito). Ele vai gerar um link "feio" (ex: `dashboard-ipfonte.onrender.com`).
2. **Embutir no seu Site** (`ipfonte.org`). Criaremos uma página no seu GitHub Pages que carrega o dashboard "dentro" dela. Assim o usuário vê o endereço bonito.

---

## Passo 1: Subir o Código do Dashboard para o GitHub
Como esta pasta ainda não é um repositório Git, precisamos configurá-la.

1. Entre no seu GitHub e crie um **Novo Repositório** chamado `dashboard-financeiro` (pode ser Privado ou Público).
2. Não marque "Add README" nem "Add .gitignore". Crie vazio.
3. Copie o link do repositório (ex: `https://github.com/seu-usuario/dashboard-financeiro.git`).
4. No terminal do VS Code (aqui), rode os comandos (substitua o link):

```powershell
cd C:\projetos\Dashboard_Financeiro
git init
git add .
git commit -m "Primeira versão do dashboard"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/dashboard-financeiro.git
git push -u origin main
```

## Passo 2: Criar o Servidor no Render
1. Crie conta em [render.com](https://render.com).
2. Clique **New +** -> **Web Service**.
3. Conecte seu GitHub e escolha o repo `dashboard-financeiro`.
4. Preencha:
   - **Name:** `dash-ipfonte`
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:server`
   - **Instance Type:** Free
5. Clique **Create Web Service**.
6. Copie a URL que ele gerar (ex: `https://dash-ipfonte.onrender.com`).

## Passo 3: Criar a Página no Site da Igreja (ipfonte.org)
Agora vamos fazer o endereço `ipfonte.org/tesouraria/relatorio` funcionar.

1. Vá no repositório do seu site principal (`site igreja`).
2. Crie uma pasta chamada `tesouraria`.
3. Dentro dela, crie uma pasta chamada `relatorio`.
4. Dentro de `relatorio`, crie um arquivo `index.html` com este código:

```html
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório Financeiro - IP Fonte</title>
    <style>
        body, html { margin: 0; padding: 0; height: 100%; overflow: hidden; }
        iframe { width: 100%; height: 100%; border: none; display: block; }
    </style>
</head>
<body>
    <!-- Substitua pelo link do Render -->
    <iframe src="https://dash-ipfonte.onrender.com"></iframe>
</body>
</html>
```

## Resultado Final
- O usuário acessa `ipfonte.org/tesouraria/relatorio`.
- O site carrega o `index.html`.
- O `index.html` abre uma janela (iframe) mostrando o sistema que está rodando no Render.
- O sistema pede a senha (`ipb2025`).
