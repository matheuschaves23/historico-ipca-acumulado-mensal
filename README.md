# Pipeline de dados – IPCA (IBGE/SIDRA, Tabela 7060)

Projeto final da disciplina **Linguagens de Programação – Engenharia de Dados (UNIFOR)**.
Professor: Ms. Alex Lima.

O pipeline conecta na **API do IBGE (SIDRA)**, baixa os dados do IPCA dos **últimos 3 anos**
(ano atual e os dois anteriores) e gera uma tabela analítica pronta para uso, com uma linha por
**mês × produto** (índice geral, grupos, subgrupos, itens e subitens).

> Fonte: [SIDRA – Tabela 7060](https://sidra.ibge.gov.br/tabela/7060) – IPCA: variação mensal,
> acumulada no ano, acumulada em 12 meses e peso mensal, para o índice geral, grupos, subgrupos,
> itens e subitens de produtos e serviços (a partir de janeiro/2020).

```
API do IBGE ──► Extrair ──► data/input.csv ──► Transformar ──► data/stage.csv ──► Carregar ──► data/output.csv
                                                                                              data/ipca.db
```

---

## Como executar

Pré-requisitos: **Python 3.10 ou superior** e acesso à internet (para a API do IBGE).

```bash
# 1. Clonar o repositório
git clone https://github.com/matheuschaves23/historico-ipca-acumulado-mensal
cd historico-ipca-acumulado-mensal

# 2. Criar e ativar o ambiente virtual
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (PowerShell)
source .venv/bin/activate         # Linux / macOS

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Executar o pipeline (sempre a partir da raiz do projeto)
python src/main.py
```

### Saída esperada no terminal

```
Executando tarefa: Extrair
  Baixando Variação mensal...
  Baixando Variação acumulada no ano...
  Baixando Variação acumulada em 12 meses...
  Baixando Peso mensal...
  62152 linhas extraídas (34 meses).
Tarefa Extrair finalizada com sucesso.

Executando tarefa: Transformar
  15538 linhas no stage (457 categorias).
Tarefa Transformar finalizada com sucesso.

Executando tarefa: Carregar
  Tabela salva em data/output.csv
  Tabela salva em data/ipca.db
Tarefa Carregar finalizada com sucesso.

Pipeline finalizada com sucesso.
```

Os números de linhas e meses mudam conforme a data de execução, pois o pipeline sempre busca os
3 anos mais recentes. Os valores acima são de dezembro de 2026 (jan/2024 a out/2026). Caso vire um ano, o terceiro ano mais antigo é removido e se inicia a construção do novo ano

### Conteúdo de `logs/execucao.log`

```
[2026-12-08 22:20:11] Extrair: 62152 linhas salvas em data/input.csv
[2026-12-08 22:20:11] Extrair: OK - 9.512s
[2026-12-08 22:20:12] Transformar: 15538 linhas salvas em data/stage.csv
[2026-12-08 22:20:12] Transformar: OK - 0.247s
[2026-12-08 22:20:12] Carregar: 15538 linhas gravadas em 2 destinos
[2026-12-08 22:20:12] Carregar: OK - 0.141s
```

Se uma tarefa falhar, ela é registrada como `ERRO` (com a mensagem) e as seguintes como
`NAO EXECUTADA`. Falhas de conexão com a API geram avisos de nova tentativa (`tentativa 1/3 falhou`).

---

## Estrutura do projeto

```
historico-ipca-acumulado-mensal/
├── src/
│   ├── main.py             # Executável principal: monta e executa o pipeline
│   ├── task.py             # Classe base abstrata Task
│   ├── pipeline.py         # Classe Pipeline (executa as tarefas em ordem)
│   ├── exceptions.py       # Hierarquia de exceções do projeto
│   ├── fontes.py           # Fontes de dados (Strategy): FonteAPI
│   ├── destinos.py         # Destinos da carga (Strategy): DestinoCSV, DestinoSQLite
│   ├── tasks/
│   │   ├── extrair.py      # Tarefa: Extração
│   │   ├── transformar.py  # Tarefa: Transformação
│   │   └── load.py         # Tarefa: Carga
│   └── utils/
│       ├── decorators.py   # @registrar_execucao e @retry
│       └── logger.py       # Configuração do arquivo de log
├── data/
│   ├── input.csv           # Dados brutos extraídos da API
│   ├── stage.csv           # Dados processados
│   ├── output.csv          # Dados analíticos (tabela final)
│   └── ipca.db             # Dados analíticos em banco SQLite
├── logs/
│   └── execucao.log        # Log de execuções do pipeline
├── requirements.txt
└── README.md
```

---

## Etapas do pipeline

### 1. Extração – `Extrair`

* Consulta a API de metadados do IBGE para descobrir quais meses estão disponíveis e mantém
  apenas os **3 últimos anos** (ex.: em 2026 → 2024, 2025 e 2026; em 2027 → 2025, 2026 e 2027).
* Baixa as 4 variáveis da tabela para o Brasil e todas as 457 categorias da classificação 315.
* A API do SIDRA limita a quantidade de valores por consulta, por isso os dados são pedidos
  **por variável e em lotes de 12 meses**.
* Falhas de conexão são repetidas automaticamente até 3 vezes (decorator `@retry`).
* Valida as colunas e o **mínimo de 10.000 registros** exigido no enunciado.
* Salva `data/input.csv` **sem nenhuma alteração** nos valores (colunas `mes`, `variavel`,
  `categoria`, `valor`).

### 2. Transformação – `Transformar`

| Passo | Antes | Depois |
|---|---|---|
| Mês (regex) | `janeiro 2026` | `2026-01-01` (data) |
| Valor | `"0.33"`, `"..."`, `"-"` | `0.33` (número) ou vazio |
| Variável | `IPCA - Variação mensal` | `variacao_mensal` |
| Pivot | 4 linhas por produto/mês (uma por variável) | 1 linha por produto/mês, 1 coluna por variável |
| Categoria (regex) | `1101002.Arroz` | código `1101002`, descrição `Arroz` |
| Nível | tamanho do código | `Grupo`, `Subgrupo`, `Item`, `Subitem`, `Índice geral` |
| Hierarquia | código `1101002` | grupo `Alimentação e bebidas`, subgrupo `Alimentação no domicílio`, item `Cereais, leguminosas e oleaginosas` |

Cada passo valida os dados e lança `ErroValidacao` se encontrar algo fora do padrão
(mês desconhecido, valor que não é número, registro duplicado etc.). Resultado: `data/stage.csv`.

### 3. Carga – `Carregar`

* Lê o stage e acrescenta as colunas `ano`, `mes` e **`contribuicao_mensal_pp`**
  (peso × variação ÷ 100): quantos pontos percentuais o produto contribuiu para o IPCA do mês.
* Valida a tabela final (não vazia, sem duplicados, com o índice geral).
* Grava em dois destinos:
  * `data/output.csv` – separador `;` e decimal `,`, abre direto no Excel em português;
  * `data/ipca.db` – banco SQLite com a tabela `ipca`.

**Conferência:** a soma das contribuições dos 9 grupos reproduz a variação do índice geral do mês
(ex.: jan/2024 → 0,42% nos dois casos).

#### Colunas da tabela final

| Coluna | Descrição |
|---|---|
| `data`, `ano`, `mes` | Mês de referência |
| `codigo` | Código do produto no IPCA (vazio para o índice geral) |
| `descricao` | Nome do produto ou serviço |
| `nivel` | Índice geral, Grupo, Subgrupo, Item ou Subitem |
| `grupo`, `subgrupo`, `item` | Categorias "pai" na hierarquia |
| `variacao_mensal` | Variação no mês (%) |
| `variacao_acumulada_ano` | Variação acumulada no ano (%) |
| `variacao_acumulada_12m` | Variação acumulada em 12 meses (%) |
| `peso_mensal` | Peso no índice (%) |
| `contribuicao_mensal_pp` | Contribuição para o IPCA do mês (pontos percentuais) |

#### Exemplos de uso

```python
import pandas as pd

ipca = pd.read_csv("data/output.csv", sep=";", decimal=",", parse_dates=["data"])

# IPCA acumulado em 12 meses
ipca[ipca["nivel"] == "Índice geral"][["data", "variacao_acumulada_12m"]]

# Os 10 subitens que mais pressionaram a inflação no último mês
ultimo_mes = ipca[(ipca["data"] == ipca["data"].max()) & (ipca["nivel"] == "Subitem")]
ultimo_mes.nlargest(10, "contribuicao_mensal_pp")[["descricao", "variacao_mensal", "contribuicao_mensal_pp"]]
```

```sql
-- sqlite3 data/ipca.db
SELECT data, variacao_mensal, variacao_acumulada_12m
FROM ipca
WHERE nivel = 'Índice geral'
ORDER BY data DESC;
```

---

## Conceitos da disciplina aplicados

| Conceito | Onde |
|---|---|
| **Classe abstrata, herança e polimorfismo** | `Task` (ABC) com o método abstrato `executar()`; `Extrair`, `Transformar` e `Carregar` herdam dela. O `Pipeline` chama `run()` em todas sem saber qual é qual |
| **Composição** | `Pipeline` guarda uma lista de tarefas; `Carregar` guarda uma lista de destinos |
| **Decorators** | `@registrar_execucao` (mensagens no terminal, tempo com `perf_counter` e log) e `@retry` (novas tentativas em falhas de conexão) |
| **Tratamento de exceções** | Hierarquia própria: `ErroPipeline` → `ErroExtracao`, `ErroTransformacao`, `ErroCarga`, `ErroValidacao`. Erros técnicos (requests, pandas) são convertidos nos erros do projeto; o `Pipeline` interrompe na primeira falha |
| **Padrão Strategy** | `Fonte` → `FonteAPI` (de onde ler) e `Destino` → `DestinoCSV`, `DestinoSQLite` (onde gravar). As tarefas recebem a estratégia pronta |
| **Princípios SOLID** | Responsabilidade única (cada método da Transformação faz um passo); aberto/fechado (novos destinos sem alterar `Carregar`); dependência de abstrações (`Extrair` depende de `Fonte`, não da API) |
| **Logs em arquivo** | `logging` configurado em `utils/logger.py`, gravando em `logs/execucao.log` |
| **Regex** | Leitura do mês (`janeiro 2026`) e separação de código e nome (`1101002.Arroz`) |
| **Módulos e pacotes** | `tasks/` e `utils/` são pacotes; bloco `if __name__ == "__main__"` no executável |
| **pathlib** | Caminhos dos arquivos com `Path` |
