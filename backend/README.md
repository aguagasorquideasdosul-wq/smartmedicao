# Sistema de Gestão de Leituras de Água e Gás

Este projeto tem como objetivo realizar o controle de leituras mensais, cálculos de consumo e tarifação de água e gás em condomínios com múltiplos apartamentos e prédios.

---

## 📦 Estrutura do Projeto

- `scripts/` — Contém os scripts de importação e cálculo
  - `import/` — Scripts para importar dados de CSV e JSON
  - `compute/` — Scripts para calcular consumos e valores
  - `utils/` — Utilitários de banco de dados
- `tarifas/` — Módulos para cálculo de tarifas (linear, por faixa, etc.)
- `data/` — Local para armazenar arquivos CSV e JSON
- `config.py` — Caminho do banco de dados SQLite

---

## 🧱 Estrutura das Tabelas Principais

### `predios`
| Campo       | Tipo     | Descrição                      |
|-------------|----------|-------------------------------|
| id          | INTEGER  | Chave primária                |
| nome        | TEXT     | Nome do prédio (único)        |
| cnpj        | TEXT     | CNPJ do condomínio            |
| sindico     | TEXT     | Nome do síndico               |
| telefone    | TEXT     | Contato                       |
| email       | TEXT     | Email do condomínio           |

### `apartamentos`
| Campo       | Tipo     | Descrição                      |
|-------------|----------|-------------------------------|
| id          | INTEGER  | Chave primária                |
| predio_id   | INTEGER  | Referência ao prédio          |
| nome_apto   | TEXT     | Nome do apartamento (ex: 101A)|
| proprietario| TEXT     | Nome do morador ou dono       |
| email       | TEXT     | Contato                       |
| telefone    | TEXT     | Contato                       |

### `medidores`
| Campo             | Tipo     | Descrição                                  |
|------------------|----------|---------------------------------------------|
| id               | INTEGER  | Chave primária                              |
| apto_id          | INTEGER  | Referência ao apartamento                   |
| tipo             | TEXT     | `'agua'` ou `'gas'`                         |
| data_instalacao  | DATE     | Data de instalação                          |
| data_remocao     | DATE     | Data de remoção (se houver)                 |
| leitura_inicial  | NUMERIC  | Leitura inicial registrada                  |
| leitura_final    | NUMERIC  | Leitura final (caso removido)               |

### `leituras`
| Campo         | Tipo     | Descrição                                  |
|---------------|----------|---------------------------------------------|
| id            | INTEGER  | Chave primária                              |
| medidor_id    | INTEGER  | Referência ao medidor                       |
| data_leitura  | DATE     | Data da leitura                             |
| valor         | NUMERIC  | Valor lido no medidor                       |

### `consumos`
| Campo             | Tipo     | Descrição                                  |
|------------------|----------|---------------------------------------------|
| id               | INTEGER  | Chave primária                              |
| apto_id          | INTEGER  | Apartamento                                 |
| tipo             | TEXT     | `'agua'` ou `'gas'`                         |
| mes_ano          | TEXT     | Formato YYYY-MM                             |
| consumo          | NUMERIC  | Valor em m³                                 |
| metodo_tarifario | TEXT     | Método aplicado                             |
| valor            | NUMERIC  | Valor final com tarifa                      |
| desconto         | NUMERIC  | Desconto aplicado, se houver                |

---

## 📥 Scripts de Importação

Os scripts da pasta `scripts/import/` recebem arquivos `.csv` (ou `.json`) com dados históricos.

Cada script já está documentado internamente com:

- Campos esperados
- Separador e codificação
- Exemplo de linha
- Comando de execução

---

## 🧪 Como rodar os testes automatizados

- Em Bash/Linux/Mac:
  ```bash
  TEST_MODE=1 python -m tests.test_nome_do_script
  ```

- Em PowerShell (Windows):
  ```powershell
  $env:TEST_MODE="1"; python -m tests.test_nome_do_script
  ```
  

## ⚙️ Cálculo e Tarifação

- Consumos são calculados com base em leituras mensais.
- Tarifas podem seguir diferentes métodos:
  - Linear
  - Por faixa
  - Por faixa com rateio da diferença
  - Rateio total da fatura do prédio
- O método aplicado pode variar por prédio, tipo e período, definido na tabela `metodos_prediais`.

---

## 📈 Futuros recursos

- Geração de faturas mensais automáticas
- Relatórios avançados por consumo, por unidade e por comparação histórica
- Interface web para administração dos dados

---

