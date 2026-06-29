import requests
import pandas as pd
import json

lista_ceps = ['03380-260','03275-000']

for i in range(len(lista_ceps)):
    try:
        url = f'https://viacep.com.br/ws/{lista_ceps[i]}/json/'
        cep = requests.get(url)
    
        retorno = json.loads(cep.text)

    except:
        print('Erro')

## Geração do arquivo CSV ##
# Cria DataFrame
df = pd.DataFrame({
    'CEP': lista_ceps,
    'Logradouro': [retorno.get('logradouro', 'Não encontrado') for retorno in [json.loads(requests.get(f"https://viacep.com.br/ws/{cep}/json/").text) for cep in lista_ceps]],
    'Bairro': [retorno.get('bairro', 'Não encontrado') for retorno in [json.loads(requests.get(f"https://viacep.com.br/ws/{cep}/json/").text) for cep in lista_ceps]],
    'Cidade': [retorno.get('localidade', 'Não encontrado') for retorno in [json.loads(requests.get(f"https://viacep.com.br/ws/{cep}/json/").text) for cep in lista_ceps]],
    'UF': [retorno.get('uf', 'Não encontrado') for retorno in [json.loads(requests.get(f"https://viacep.com.br/ws/{cep}/json/").text) for cep in lista_ceps]]
})
# Salva em CSV
df.to_csv("lista_de_ceps_simples.csv", index=False)
