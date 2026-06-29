"""
RPA 2 - Coleta de Endereços via API ViaCEP
===========================================
Consulta dados de CEPs usando a API pública ViaCEP (https://viacep.com.br).
Arquitetura: MVC simplificado
  - Model:      Classe Endereco (dados)
  - View:       Funções de exibição e exportação
  - Controller: Classe ApiController (orquestração)
"""

import csv
import time
from dataclasses import dataclass
from typing import Optional

import requests
from requests.exceptions import (
    ConnectionError,
    HTTPError,
    RequestException,
    Timeout,
)

# ---------------------------------------------------------------------------
# MODEL
# ---------------------------------------------------------------------------

@dataclass
class Endereco:
    """Representa o endereço retornado pela API para um CEP."""
    cep: str
    logradouro: str = ""
    bairro: str = ""
    cidade: str = ""
    uf: str = ""
    status: str = "pendente"      # pendente | ok | erro
    mensagem_erro: str = ""

    @classmethod
    def from_api_response(cls, cep: str, dados: dict) -> "Endereco":
        """Cria um Endereco a partir do dicionário retornado pela API."""
        return cls(
            cep=cep,
            logradouro=dados.get("logradouro", ""),
            bairro=dados.get("bairro", ""),
            cidade=dados.get("localidade", ""),
            uf=dados.get("uf", ""),
            status="ok",
        )


# ---------------------------------------------------------------------------
# VIEW
# ---------------------------------------------------------------------------

def exibir_resultado(enderecos: list[Endereco]) -> None:
    """Imprime os resultados no console de forma legível."""
    print("\n" + "=" * 75)
    print(f"{'CEP':<14} {'LOGRADOURO':<30} {'BAIRRO':<18} {'CIDADE':<14} {'UF'}")
    print("=" * 75)
    for e in enderecos:
        if e.status == "ok":
            print(f"{e.cep:<14} {e.logradouro:<30} {e.bairro:<18} {e.cidade:<14} {e.uf}")
        else:
            print(f"{e.cep:<14} ERRO: {e.mensagem_erro}")
    print("=" * 75)


def salvar_csv(enderecos: list[Endereco], caminho: str = "lista_de_ceps.csv") -> None:
    """Persiste os resultados em um arquivo CSV."""
    cabecalho = ["CEP", "Logradouro", "Bairro", "Cidade", "UF", "Status", "Mensagem de Erro"]
    with open(caminho, mode="w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=cabecalho)
        escritor.writeheader()
        for e in enderecos:
            escritor.writerow({
                "CEP": e.cep,
                "Logradouro": e.logradouro,
                "Bairro": e.bairro,
                "Cidade": e.cidade,
                "UF": e.uf,
                "Status": e.status,
                "Mensagem de Erro": e.mensagem_erro,
            })
    print(f"\nArquivo CSV salvo em: {caminho}")


# ---------------------------------------------------------------------------
# CONTROLLER
# ---------------------------------------------------------------------------

class ApiController:
    """
    Orquestra as consultas à API ViaCEP.
    Responsável por fazer as requisições HTTP, tratar erros e formatar dados.
    """

    BASE_URL = "https://viacep.com.br/ws/{cep}/json/"
    TIMEOUT = 10          # segundos de espera pela resposta
    RETRY_LIMIT = 3       # tentativas por CEP em caso de falha de rede
    DELAY_ENTRE_CEPS = 0.5  # segundos entre requisições (respeita o rate limit)

    def __init__(self, ceps: list[str]):
        self.enderecos = [Endereco(cep=c) for c in ceps]
        # Sessão reutilizada para maior eficiência (keep-alive)
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "rpa2-viacep-scraper/1.0",
        })

    # --- Lógica de consulta ---

    def _consultar_cep(self, endereco: Endereco) -> None:
        """Consulta um CEP na API com retentativas em caso de falha de rede."""
        # Remove caracteres não numéricos para garantir formato aceito pela API
        cep_limpo = "".join(c for c in endereco.cep if c.isdigit())
        url = self.BASE_URL.format(cep=cep_limpo)

        for tentativa in range(1, self.RETRY_LIMIT + 1):
            try:
                resposta = self.session.get(url, timeout=self.TIMEOUT)
                resposta.raise_for_status()  # levanta HTTPError para status 4xx/5xx

                dados = resposta.json()

                # A API retorna {"erro": true} para CEPs inexistentes
                if dados.get("erro"):
                    endereco.status = "erro"
                    endereco.mensagem_erro = "CEP não encontrado"
                    return

                # Preenche o model com os dados retornados
                novo = Endereco.from_api_response(endereco.cep, dados)
                endereco.logradouro = novo.logradouro
                endereco.bairro = novo.bairro
                endereco.cidade = novo.cidade
                endereco.uf = novo.uf
                endereco.status = "ok"
                return  # sucesso — sai do loop

            except Timeout:
                msg = f"Timeout na tentativa {tentativa}/{self.RETRY_LIMIT}"
                print(f"  [{endereco.cep}] {msg}")
                if tentativa == self.RETRY_LIMIT:
                    endereco.status = "erro"
                    endereco.mensagem_erro = "Timeout após todas as tentativas"

            except ConnectionError:
                endereco.status = "erro"
                endereco.mensagem_erro = "Sem conexão com a internet"
                return  # sem retentativa — problema de rede local

            except HTTPError as exc:
                endereco.status = "erro"
                endereco.mensagem_erro = f"Erro HTTP {exc.response.status_code}"
                return

            except RequestException as exc:
                endereco.status = "erro"
                endereco.mensagem_erro = str(exc)
                return

            except ValueError:
                # Resposta não é JSON válido
                endereco.status = "erro"
                endereco.mensagem_erro = "Resposta inválida da API"
                return

            time.sleep(1)  # pequena pausa antes da retentativa

    # --- Ponto de entrada ---

    def executar(self) -> list[Endereco]:
        """Executa as consultas para todos os CEPs e retorna os resultados."""
        try:
            for endereco in self.enderecos:
                print(f"Consultando CEP: {endereco.cep}...")
                self._consultar_cep(endereco)
                time.sleep(self.DELAY_ENTRE_CEPS)
        finally:
            self.session.close()

        return self.enderecos


# ---------------------------------------------------------------------------
# EXECUÇÃO
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    CEPS = ["03380-260", "03275-000"]

    print("Iniciando coleta de endereços via API ViaCEP...")
    controller = ApiController(ceps=CEPS)
    resultados = controller.executar()

    exibir_resultado(resultados)
    salvar_csv(resultados)
