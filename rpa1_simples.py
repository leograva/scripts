#importação de bibliotecas
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException
)
import pandas as pd

# Abre o driver do navegador
driver = webdriver.Chrome()

# Lista de ações
lista_acoes = ['MGLU3', 'ITSA4']
lista_valores = []

try:
    # Percorre lista de ações
    for acao in lista_acoes:
        # Monta a url passando o item da lista como parâmetro
        url = f'https://statusinvest.com.br/acoes/{acao}'
        
        try:
            # Abre a URL com o Selenium
            driver.get(url)

            # Busca o elemento com o valor da ação - aguarda o carregamento
            valor_acao = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located(
                    (By.XPATH, '//*[@id="main-2"]/div[2]/div/div[1]/div/div[1]/div/div[1]/strong')
                )
            )

            # Adiciona o valor encontrato na lista de valores
            lista_valores.append(valor_acao.text)
            
        # Tratativa de erro - Timeout
        except TimeoutException:
            print(f'Erro: Tempo de espera excedido para {acao}.')
            lista_valores.append("Timeout")
        # Tratativa de erro - Elemento não encontrado
        except NoSuchElementException:
            print(f'Erro: Não foi encontrado o preço da ação {acao}.')
            lista_valores.append("Não encontrado")
        # Tratativa de erro - Genérica
        except Exception as e:
            print(f'Erro ao consultar {acao}: {e}')
            lista_valores.append("Erro")
            
# Except se caso o webdriver não iniciar
except WebDriverException as e:
    print(f'Erro ao iniciar ou utilizar o ChromeDriver: {e}')
    
# Encerra o driver no final da execução
finally:
    driver.quit()

## Geração do arquivo CSV ##
# Cria DataFrame
df = pd.DataFrame({
    'Ação': lista_acoes,
    'Valor (R$)': lista_valores
})

# Salva em CSV
df.to_csv("lista_de_acoes_simples.csv", index=False, sep=";")

print("\nArquivo CSV criado com sucesso!")
print(df)
