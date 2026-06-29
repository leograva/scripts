# RPA Scripts — Coleta de Dados Automatizada

Dois scripts Python que automatizam a coleta de dados de fontes distintas e salvam os resultados em arquivos CSV.

| Script | Técnica | Fonte | Saída |
|--------|---------|-------|-------|
| `rpa1.py` | Web Scraping (Selenium) | [StatusInvest](https://statusinvest.com.br) | `lista_de_acoes.csv` |
| `rpa2.py` | API pública (ViaCEP) | [ViaCEP](https://viacep.com.br) | `lista_de_ceps.csv` |

---

## Pré-requisitos

- Python 3.11 ou superior
- Google Chrome instalado (para o `rpa1.py`)
- ChromeDriver compatível com a versão do Chrome ([download](https://chromedriver.chromium.org/downloads)) — ou use o `webdriver-manager` para gerenciamento automático

---

## Instalação

### 1. Clone o repositório (ou extraia os arquivos)

```bash
git clone <url-do-repositorio>
cd scripts
```

### 2. Crie e ative um ambiente virtual (recomendado)

```bash
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
.venv\Scripts\activate           # Windows
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

---

## Execução

### rpa1.py — Web Scraping de Cotações de Ações

Coleta o preço atual das ações listadas diretamente da página do StatusInvest.

```bash
python rpa1.py
```

**O que acontece:**
1. Abre o Chrome em modo headless (sem janela visível)
2. Acessa a página de cada ação na lista `ACOES`
3. Extrai o valor atual via XPath
4. Salva os resultados em `lista_de_acoes.csv`

**Personalizando as ações coletadas:**

Edite a variável `ACOES` no final do arquivo:

```python
ACOES = ["MGLU3", "ITSA4", "PETR4"]
```

**Saída CSV esperada:**

```
Ação,Valor (R$),Status,Mensagem de Erro
MGLU3,9.87,ok,
ITSA4,10.23,ok,
```

---

### rpa2.py — Consulta de Endereços via API ViaCEP

Consulta dados de endereços a partir de uma lista de CEPs usando a API REST pública do ViaCEP. Não requer autenticação.

```bash
python rpa2.py
```

**O que acontece:**
1. Faz uma requisição GET para cada CEP em `CEPS`
2. Formata os dados recebidos (logradouro, bairro, cidade, UF)
3. Salva os resultados em `lista_de_ceps.csv`

**Personalizando os CEPs consultados:**

Edite a variável `CEPS` no final do arquivo:

```python
CEPS = ["01310-100", "03380-260", "03275-000"]
```

**Saída CSV esperada:**

```
CEP,Logradouro,Bairro,Cidade,UF,Status,Mensagem de Erro
03380-260,Rua Exemplo,Bairro X,São Paulo,SP,ok,
03275-000,Avenida Exemplo,Bairro Y,São Paulo,SP,ok,
```

---

## Arquitetura

Ambos os scripts seguem o padrão **MVC simplificado**, com separação clara de responsabilidades:

```
┌─────────────┐     ┌─────────────────────┐     ┌───────────────────────┐
│    MODEL     │     │    CONTROLLER        │     │        VIEW           │
│  (dataclass) │◄────│  (orquestração e     │────►│  (exibição e         │
│  Acao /      │     │   tratamento de      │     │   exportação CSV)     │
│  Endereco    │     │   erros)             │     │                       │
└─────────────┘     └─────────────────────┘     └───────────────────────┘
```

- **Model** — `Acao` e `Endereco`: estruturas de dados puras (`dataclass`), sem lógica de negócio.
- **Controller** — `ScrapingController` e `ApiController`: orquestram a coleta, tratam exceções e aplicam retentativas.
- **View** — `exibir_resultado` e `salvar_csv`: responsáveis pela formatação e persistência dos dados.

---

## Tratamento de Erros

### rpa1.py
| Exceção | Comportamento |
|---------|---------------|
| `TimeoutException` | Retenta até `RETRY_LIMIT` vezes, depois marca como erro |
| `NoSuchElementException` | Marca como erro imediatamente (estrutura da página mudou) |
| `WebDriverException` | Encerra a execução com mensagem de erro fatal |
| Exceção genérica | Capturada e registrada no CSV |

### rpa2.py
| Exceção | Comportamento |
|---------|---------------|
| `Timeout` | Retenta até `RETRY_LIMIT` vezes, depois marca como erro |
| `ConnectionError` | Marca como erro imediatamente (sem retentativa) |
| `HTTPError` | Registra o código HTTP no campo de erro |
| `{"erro": true}` da API | CEP inválido/inexistente registrado como erro |
| `ValueError` | Resposta não-JSON tratada como erro |

---

## Estrutura do Projeto

```
scripts/
├── rpa1.py              # Script de web scraping (Selenium)
├── rpa2.py              # Script de API (ViaCEP)
├── requirements.txt     # Dependências Python
├── readme.md            # Este arquivo
├── lista_de_acoes.csv   # Gerado pelo rpa1.py
└── lista_de_ceps.csv    # Gerado pelo rpa2.py
```

---

## Observações

- O `rpa1.py` usa `--headless=new` por padrão. Para ver o browser em ação durante o debug, instancie o controller com `headless=False`.
- O `rpa2.py` reutiliza uma única sessão HTTP (`requests.Session`) para maior eficiência.
- Ambos os scripts aplicam um delay entre requisições para respeitar os servidores consultados.
