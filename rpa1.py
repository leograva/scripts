"""
RPA 1 - Web Scraping de Cotações de Ações
==========================================
Coleta cotações de ações do site StatusInvest usando Selenium.
Arquitetura: MVC simplificado
  - Model:      Classe Acao (dados)
  - View:       Funções de exibição e exportação
  - Controller: Classe ScrapingController (orquestração)
"""

import csv
import time
from dataclasses import dataclass, field
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
)

# ---------------------------------------------------------------------------
# MODEL
# ---------------------------------------------------------------------------

@dataclass
class Acao:
    """Representa uma ação com seu código e valor coletado."""
    codigo: str
    valor: Optional[str] = None
    status: str = "pendente"       # pendente | ok | erro
    mensagem_erro: str = ""


# ---------------------------------------------------------------------------
# VIEW
# ---------------------------------------------------------------------------

def exibir_resultado(acoes: list[Acao]) -> None:
    """Imprime os resultados no console de forma legível."""
    print("\n" + "=" * 45)
    print(f"{'CÓDIGO':<12} {'VALOR (R$)':<15} {'STATUS'}")
    print("=" * 45)
    for acao in acoes:
        valor = acao.valor if acao.valor else acao.mensagem_erro
        print(f"{acao.codigo:<12} {valor:<15} {acao.status}")
    print("=" * 45)


def salvar_csv(acoes: list[Acao], caminho: str = "lista_de_acoes.csv") -> None:
    """Persiste os resultados em um arquivo CSV.

    Usa ponto-e-vírgula como delimitador para evitar conflito com a vírgula
    presente nos valores monetários no formato brasileiro (ex: 9,87).
    """
    cabecalho = ["Ação", "Valor (R$)", "Status", "Mensagem de Erro"]
    with open(caminho, mode="w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=cabecalho, delimiter=";")
        escritor.writeheader()
        for acao in acoes:
            escritor.writerow({
                "Ação": acao.codigo,
                "Valor (R$)": acao.valor or "",
                "Status": acao.status,
                "Mensagem de Erro": acao.mensagem_erro,
            })
    print(f"\nArquivo CSV salvo em: {caminho}")


# ---------------------------------------------------------------------------
# CONTROLLER
# ---------------------------------------------------------------------------

class ScrapingController:
    """
    Orquestra o processo de scraping.
    Responsável por criar o driver, iterar as ações e tratar exceções.
    """

    BASE_URL = "https://statusinvest.com.br/acoes/{codigo}"
    XPATH_VALOR = (
        '//*[@id="main-2"]/div[2]/div/div[1]/div/div[1]/div/div[1]/strong'
    )
    TIMEOUT = 15          # segundos de espera pelo elemento
    RETRY_LIMIT = 2       # tentativas por ação em caso de timeout
    DELAY_ENTRE_ACOES = 2 # segundos entre requisições (evita bloqueio)

    def __init__(self, acoes: list[str], headless: bool = True):
        self.acoes = [Acao(codigo=c) for c in acoes]
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None

    # --- Configuração do driver ---

    def _criar_driver(self) -> webdriver.Chrome:
        """Configura o ChromeDriver com opções para reduzir chance de bloqueio."""
        opcoes = Options()
        if self.headless:
            opcoes.add_argument("--headless=new")
        # Opções que reduzem a detecção como bot
        opcoes.add_argument("--disable-blink-features=AutomationControlled")
        opcoes.add_experimental_option("excludeSwitches", ["enable-automation"])
        opcoes.add_experimental_option("useAutomationExtension", False)
        opcoes.add_argument(
            "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        )
        opcoes.add_argument("--no-sandbox")
        opcoes.add_argument("--disable-dev-shm-usage")
        return webdriver.Chrome(options=opcoes)

    # --- Lógica de coleta ---

    def _coletar_valor(self, acao: Acao) -> None:
        """Tenta coletar o valor de uma ação, com retentativas em caso de timeout."""
        url = self.BASE_URL.format(codigo=acao.codigo.lower())

        for tentativa in range(1, self.RETRY_LIMIT + 1):
            try:
                self.driver.get(url)
                elemento = WebDriverWait(self.driver, self.TIMEOUT).until(
                    EC.presence_of_element_located((By.XPATH, self.XPATH_VALOR))
                )
                acao.valor = elemento.text.strip()
                acao.status = "ok"
                return  # sucesso — sai do loop de retentativas

            except TimeoutException:
                msg = f"Timeout na tentativa {tentativa}/{self.RETRY_LIMIT}"
                print(f"  [{acao.codigo}] {msg}")
                if tentativa == self.RETRY_LIMIT:
                    acao.status = "erro"
                    acao.mensagem_erro = "Timeout após todas as tentativas"

            except NoSuchElementException:
                acao.status = "erro"
                acao.mensagem_erro = "Elemento de preço não encontrado na página"
                return  # sem retentativa — estrutura da página mudou

            except Exception as exc:
                acao.status = "erro"
                acao.mensagem_erro = str(exc)
                return

            time.sleep(1)  # pequena pausa antes da retentativa

    # --- Ponto de entrada ---

    def executar(self) -> list[Acao]:
        """Executa o scraping para todas as ações e retorna os resultados."""
        try:
            self.driver = self._criar_driver()
            # Oculta a propriedade 'webdriver' do navigator (anti-detecção)
            self.driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
            )

            for acao in self.acoes:
                print(f"Coletando: {acao.codigo}...")
                self._coletar_valor(acao)
                time.sleep(self.DELAY_ENTRE_ACOES)

        except WebDriverException as exc:
            print(f"Erro fatal ao inicializar o ChromeDriver: {exc}")

        finally:
            if self.driver:
                self.driver.quit()

        return self.acoes


# ---------------------------------------------------------------------------
# EXECUÇÃO
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    ACOES = ["MGLU3", "ITSA4"]

    print("Iniciando coleta de cotações via Web Scraping...")
    controller = ScrapingController(acoes=ACOES, headless=True)
    resultados = controller.executar()

    exibir_resultado(resultados)
    salvar_csv(resultados)
