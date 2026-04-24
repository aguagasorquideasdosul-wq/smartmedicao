-- Migração do SQLite para PostgreSQL
-- Execute este script no Supabase SQL Editor

-- Primeiro, desabilitar RLS temporariamente para permitir acesso
ALTER TABLE IF EXISTS predios DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS apartamentos DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS usuarios DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS usuario_predio DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS usuario_apartamento DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS medidores DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS leituras DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS leitura_imagens DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS metodos_calculo DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS tarifas_concessionaria DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS tarifas_unidades DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS faturas_prediais DISABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS consumos DISABLE ROW LEVEL SECURITY;

CREATE TABLE IF NOT EXISTS predios (
    id SERIAL PRIMARY KEY,
    nome TEXT NOT NULL UNIQUE,
    cnpj TEXT UNIQUE NOT NULL,
    sindico TEXT NOT NULL,
    telefone TEXT NOT NULL,
    email TEXT
);

CREATE TABLE IF NOT EXISTS apartamentos (
    id SERIAL PRIMARY KEY,
    predio_id INTEGER NOT NULL,
    nome_apto TEXT NOT NULL,
    proprietario TEXT NOT NULL,
    email TEXT,
    telefone TEXT,
    FOREIGN KEY (predio_id) REFERENCES predios(id),
    UNIQUE(nome_apto, predio_id)
);

-- suporte login: tabela de usuários para autenticação de moradores, administradores de prédio e administradores gerais
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    senha_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','admin_predio','morador')),
    permission_level INTEGER NOT NULL DEFAULT 1,
    ativo INTEGER DEFAULT 1,
    redefinir_senha INTEGER NOT NULL DEFAULT 0,
    logins_realizados INTEGER NOT NULL DEFAULT 0,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS usuario_predio (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL,
    predio_id INTEGER NOT NULL,
    permission_level INTEGER NOT NULL DEFAULT 2,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (predio_id) REFERENCES predios(id),
    UNIQUE(usuario_id, predio_id)
);

CREATE TABLE IF NOT EXISTS usuario_apartamento (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL,
    apartamento_id INTEGER NOT NULL,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (apartamento_id) REFERENCES apartamentos(id),
    UNIQUE(usuario_id, apartamento_id)
);

CREATE TABLE IF NOT EXISTS medidores (
    id SERIAL PRIMARY KEY,
    apto_id INTEGER NOT NULL,
    tipo TEXT CHECK(tipo IN ('agua', 'gas')) NOT NULL,
    data_instalacao DATE NOT NULL,
    data_remocao DATE,
    leitura_inicial NUMERIC,
    leitura_final NUMERIC,
    FOREIGN KEY (apto_id) REFERENCES apartamentos(id)
);

CREATE TABLE IF NOT EXISTS leituras (
    id SERIAL PRIMARY KEY,
    medidor_id INTEGER NOT NULL,
    apto_id INTEGER NOT NULL,
    tipo TEXT CHECK(tipo IN ('agua', 'gas')) NOT NULL,
    data_leitura DATE NOT NULL,
    mes_ano TEXT NOT NULL,
    valor NUMERIC NOT NULL,
    FOREIGN KEY (medidor_id) REFERENCES medidores(id),
    FOREIGN KEY (apto_id) REFERENCES apartamentos(id),
    UNIQUE(apto_id, tipo, mes_ano)
);

CREATE TABLE IF NOT EXISTS consumos (
    id SERIAL PRIMARY KEY,
    apto_id INTEGER NOT NULL,
    tipo TEXT CHECK(tipo IN ('agua', 'gas')) NOT NULL,
    mes_ano TEXT NOT NULL,
    leitura_anterior NUMERIC NOT NULL,
    leitura_atual NUMERIC NOT NULL,
    consumo NUMERIC NOT NULL,
    observacao TEXT,
    FOREIGN KEY (apto_id) REFERENCES apartamentos(id),
    UNIQUE(apto_id, tipo, mes_ano)
);

CREATE TABLE IF NOT EXISTS consumo_tarifas (
    id SERIAL PRIMARY KEY,
    consumo_id INTEGER UNIQUE,
    metodo TEXT NOT NULL,
    valor NUMERIC,
    desconto NUMERIC,
    detalhe_json TEXT,
    data_calculo DATE DEFAULT CURRENT_DATE,
    FOREIGN KEY (consumo_id) REFERENCES consumos(id)
);

CREATE TABLE IF NOT EXISTS tarifas (
    id SERIAL PRIMARY KEY,
    predio_id INTEGER NOT NULL,
    tipo TEXT CHECK(tipo IN ('agua', 'gas')) NOT NULL,
    data_inicio DATE NOT NULL,
    data_fim DATE,
    faixa_inicio NUMERIC NOT NULL,
    faixa_fim NUMERIC NOT NULL,
    preco NUMERIC NOT NULL,
    acumulado NUMERIC
);

CREATE TABLE IF NOT EXISTS contas_prediais (
    id SERIAL PRIMARY KEY,
    predio_id INTEGER NOT NULL,
    tipo TEXT CHECK(tipo IN ('agua', 'gas')) NOT NULL,
    mes_ano TEXT NOT NULL,
    valor_total NUMERIC NOT NULL,
    leitura_anterior NUMERIC,
    leitura_atual NUMERIC,
    volume_faturado NUMERIC,
    volume_residual NUMERIC,
    observacao TEXT,
    UNIQUE(predio_id, tipo, mes_ano),
    FOREIGN KEY (predio_id) REFERENCES predios(id)
);

CREATE TABLE IF NOT EXISTS metodos_prediais (
    id SERIAL PRIMARY KEY,
    predio_id INTEGER NOT NULL,
    tipo TEXT CHECK(tipo IN ('agua', 'gas')) NOT NULL,
    metodo TEXT NOT NULL,
    parametros TEXT, -- (JSON com configurações específicas do método)
    data_inicio DATE NOT NULL,
    data_fim DATE,
    FOREIGN KEY (predio_id) REFERENCES predios(id)
);

CREATE TABLE IF NOT EXISTS paths (
    id SERIAL PRIMARY KEY,
    predio_id INTEGER NOT NULL UNIQUE,
    template_predio TEXT,
    template_unidades TEXT,
    registros_path TEXT,
    FOREIGN KEY (predio_id) REFERENCES predios(id)
);

-- Nova tabela para imagens das leituras
CREATE TABLE IF NOT EXISTS leitura_imagens (
    id SERIAL PRIMARY KEY,
    leitura_id INTEGER NOT NULL,
    url TEXT NOT NULL,
    url_backup TEXT,
    tipo TEXT,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (leitura_id) REFERENCES leituras(id)
);