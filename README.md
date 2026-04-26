# Medidores App - Deploy em Ambiente Gratuito

Este guia mostra como fazer deploy da aplicação em serviços gratuitos.

## 🚀 Opção Recomendada: Railway + Supabase + Cloudflare R2

### 1. Configurar Supabase (Banco PostgreSQL)
1. Acesse [supabase.com](https://supabase.com) e crie uma conta gratuita
2. Crie um novo projeto
3. Vá para **"SQL Editor"** e execute o script `migration_postgres.sql`
4. Vá para **Settings** (ícone de engrenagem) → **Database** e procure por **"Connection method"**
5. Selecione **"URI"** (não Python ou outras opções)
6. Copie a string que aparece após "URI" (começa com `postgresql://`)

**📍 Localização atual da DATABASE_URL (2024):**
- No painel do Supabase, clique em **Settings** (ícone de engrenagem ⚙️ no menu lateral esquerdo)
- Clique em **Database**
- Procure por **"Connection method"** ou **"Connect"**
- **Selecione "URI"** (há opções como Python, Node.js, etc. - escolha URI)
- Copie a string completa que começa com `postgresql://`

**Alternativa:** Se não encontrar em Settings:
- Vá para **Configuration** no menu lateral
- Procure nas sub-opções: General, Compute and Disk, Infrastructure, etc.
- A configuração do banco pode estar em **Infrastructure** ou **Compute and Disk**
- Ou clique em **Project Settings** (se disponível)

**Se você vê "Configuration" com sub-opções:**
- Clique em **Configuration** → **Infrastructure**
- Ou **Configuration** → **Compute and Disk**
- Procure por "Database" ou "Connection string" nessas seções

**Se você encontrou código JavaScript na "Data API":**
- A URL `https://dyxmichdnjuzlhnugvud.supabase.co` é a **URL da API REST** (para JavaScript clients)
- Você precisa da **Connection String do PostgreSQL** (para conectar diretamente ao banco)
- Procure por "Database" ou "Connection pooling" em outras seções
- A string PostgreSQL começa com `postgresql://`, não `https://`

**Diferença importante:**
- **API URL**: `https://xxxxx.supabase.co` (para apps web)
- **Database URL**: `postgresql://postgres:xxxxx@db.xxxxx.supabase.co:5432/postgres` (para conectar ao banco)

**Continue procurando:**
- Saia da "Data API" e vá para outras seções
- Procure em **Settings** → **Database**
- Ou **Configuration** → **Infrastructure**
- Ou use o **SQL Editor** para executar a query que mostrei antes

**Última alternativa - Via SQL:**
- Vá para **SQL Editor**
- Execute esta query para ver informações de conexão:
```sql
SELECT 
    current_database() as database_name,
    current_user as user_name,
    inet_server_addr() as server_ip,
    inet_server_port() as server_port;
```
- A connection string geralmente segue o padrão: `postgresql://[user]:[password]@[host]:[port]/[database]`

**Exemplo de como fica:**
```
postgresql://postgres:[SENHA]@db.xxxxxxxx.supabase.co:5432/postgres
```

**Passos visuais atualizados (2024):**
1. **Settings** (⚙️) → **Database** (se disponível)
2. Ou **Configuration** → **Infrastructure/Compute and Disk**
3. Ou **Integrations** → **Data API**
4. Procure por **Connection string** ou **Database URL**
5. Copie tudo que estiver no campo de texto
6. Cole no Railway como `DATABASE_URL`

**📝 Nota:** A interface do Supabase pode mudar com frequência. Se não encontrar em lugar nenhum, procure por "Connection string", "Database URL", ou "PostgreSQL connection" em qualquer lugar do painel.

**💡 Dica rápida:** A connection string sempre começa com `postgresql://` e contém o host do Supabase (termina com `.supabase.co`).

**💡 Dica:** Você pode testar se a conexão funciona executando localmente:
```bash
# Configure DATABASE_URL no .env
python test_db.py
```
- **Exemplo:** `postgresql://postgres:abcd1234@db.xxxxxxxx.supabase.co:5432/postgres`

### 2. Configurar Cloudflare R2 (Armazenamento de Imagens)
1. Acesse [dash.cloudflare.com](https://dash.cloudflare.com) > R2
2. Crie um bucket (ex: `medidores-imagens`)
3. Vá para "Manage R2 API Tokens" e crie um token
4. Anote: `Access Key ID`, `Secret Access Key`, `Account ID`

### 3. Configurar Railway (Aplicação)
1. Acesse [railway.app](https://railway.app) e crie uma conta
2. Conecte seu repositório GitHub
3. Adicione as variáveis de ambiente:
   ```
   DATABASE_URL=postgresql://...
   SECRET_KEY=uma-chave-secreta-forte
   FLASK_ENV=production
   R2_ACCESS_KEY_ID=...
   R2_SECRET_ACCESS_KEY=...
   R2_ACCOUNT_ID=...
   R2_BUCKET_NAME=medidores-imagens
   ```
### 4. Migrar Dados (Opcional)
Se você já tem dados no SQLite local, execute:

```bash
# Configurar DATABASE_URL no .env primeiro
python migrate_data.py migrate
```

Isso migrará todos os dados do `medidores.db` para o PostgreSQL.

**Para fazer backup reverso (PostgreSQL → SQLite):**
```bash
python migrate_data.py export
```

### 5. Arquivos necessários para deploy
- `requirements.txt` (já atualizado)
- `migration_postgres.sql` (script de banco)
- `migrate_data.py` (migração de dados)
- `.env.example` (exemplo de variáveis)

## � Sobre os Scripts de Migração

### migration_postgres.sql
- ✅ **Cria apenas a estrutura** das tabelas no PostgreSQL
- ✅ **Não migra dados** - apenas schema vazio
- ✅ Inclui nova tabela `leitura_imagens` para URLs de imagens

### migrate_data.py
- 🔄 **Migra dados reais** do SQLite para PostgreSQL
- 🔄 **Preserva relacionamentos** e chaves estrangeiras
- 🔄 **Pode fazer backup reverso** (PostgreSQL → SQLite)

## �📁 Estrutura do Projeto para Deploy

```
medidores_app/
├── backend/
│   ├── main.py
│   ├── config.py (atualizado)
│   ├── database_postgres.py (novo)
│   ├── requirements.txt (atualizado)
│   └── routes/
├── app/
│   ├── app.py
│   └── templates/
├── migration_postgres.sql
├── render.yaml (novo - configuração para Render)
├── .renderignore (novo - arquivos excluídos do deploy)
└── .env.example (exemplo de variáveis de ambiente)

## 🚀 Opção Alternativa: Render + Supabase + Cloudflare R2

### 1. Configurar Supabase (Banco PostgreSQL)
Siga os mesmos passos da seção Railway acima para configurar o Supabase.

### 2. Configurar Cloudflare R2 (Armazenamento de Imagens)
Siga os mesmos passos da seção Railway acima para configurar o Cloudflare R2.

### 3. Configurar Render (Aplicação)
1. Acesse [render.com](https://render.com) e crie uma conta gratuita
2. Conecte seu repositório GitHub
3. Crie um novo **Web Service** baseado no seu repositório
4. Configure as seguintes variáveis de ambiente no painel do Render:
   ```
   DATABASE_URL=postgresql://...
   SECRET_KEY=uma-chave-secreta-forte
   FLASK_ENV=production
   R2_ACCESS_KEY_ID=...
   R2_SECRET_ACCESS_KEY=...
   R2_ACCOUNT_ID=...
   R2_BUCKET_NAME=...
   ```
5. O Render detectará automaticamente o `render.yaml` e configurará o serviço

### 4. Executar Migração do Banco
Após o deploy, execute a migração:
```bash
# Conecte ao banco via psql ou ferramenta similar
psql "DATABASE_URL" -f migration_postgres.sql
```

### 5. Acessar a Aplicação
A aplicação estará disponível na URL fornecida pelo Render (algo como `https://medidores-app.onrender.com`).

## 📁 Estrutura do Projeto para Deploy

O projeto está organizado para facilitar o deploy:

- **`.renderignore`**: Exclui arquivos desnecessários do deploy (dados legados, arquivos temporários)
- **`render.yaml`**: Configuração específica do Render
- **`backend/`**: Código principal da aplicação
- **`app/`**: Templates e assets estáticos
- **`.env.example`**: Exemplo das variáveis de ambiente necessárias

## 🔧 Desenvolvimento Local

Para desenvolvimento local:

1. Clone o repositório
2. Instale as dependências: `pip install -r backend/requirements.txt`
3. Configure as variáveis de ambiente (veja `.env.example`)
4. Execute: `python backend/main.py`

## 📊 Funcionalidades

- Cadastro de prédios, apartamentos e medidores
- Registro de leituras de água e gás
- Cálculo automático de consumos e tarifas
- Geração de relatórios em PDF e Excel
- Interface web responsiva
- Armazenamento de imagens dos medidores
├── .env.example
└── README.md
```

## 🔧 Configurações Adicionais

### main.py para produção
```python
from app.app import app

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
```

### Variáveis de ambiente obrigatórias
- `DATABASE_URL`: URL completa do PostgreSQL
- `SECRET_KEY`: Chave secreta para sessões Flask
- `R2_ACCESS_KEY_ID`: Chave de acesso R2
- `R2_SECRET_ACCESS_KEY`: Chave secreta R2
- `R2_ACCOUNT_ID`: ID da conta Cloudflare
- `R2_BUCKET_NAME`: Nome do bucket R2

## 📊 Custos Esperados
- Railway: Gratuito (até 512MB RAM, 1GB disco)
- Supabase: Gratuito (até 500MB banco)
- Cloudflare R2: Gratuito (até 10GB)

## 🔄 Próximos Passos
1. Testar localmente com PostgreSQL
2. Fazer push para GitHub
3. Conectar Railway ao repositório
4. Configurar domínio customizado (opcional)

## ❓ FAQ - Perguntas Frequentes

### O script migration_postgres.sql migra meus dados?
**Não.** Ele apenas cria a estrutura das tabelas vazias no PostgreSQL. Para migrar dados existentes do SQLite, use `python migrate_data.py migrate`.

### Posso voltar do PostgreSQL para SQLite?
**Sim.** Execute `python migrate_data.py export` para criar um backup SQLite com todos os dados do PostgreSQL.

### É obrigatório usar PostgreSQL?
**Não para desenvolvimento.** Localmente você pode continuar usando SQLite. O PostgreSQL é recomendado apenas para produção online.

### As imagens serão migradas automaticamente?
**Não.** As imagens ficam no sistema de arquivos local. Para produção, configure o Cloudflare R2 e salve apenas as URLs no banco.

### A interface do Supabase mudou, onde está a DATABASE_URL?
**A interface muda frequentemente.** Procure em:
- Settings → Database
- Configuration → Infrastructure/Compute and Disk
- Integrations → Data API (mas procure pela connection string PostgreSQL, não a URL da API)

Procure por qualquer campo que contenha `postgresql://`.

### Encontrei uma URL https://xxxxx.supabase.co, é essa?
**Não.** Essa é a URL da API REST para JavaScript clients. Você precisa da connection string PostgreSQL que começa com `postgresql://`.

## 🐛 Troubleshooting
- Verificar logs no Railway dashboard
- Testar conexão com banco via Railway shell
- Verificar se todas as variáveis de ambiente estão corretas