import requests
from bs4 import BeautifulSoup
from datetime import datetime
import pandas as pd
import os
import boto3
from io import BytesIO
from botocore.exceptions import ClientError


# Caminho do arquivo correto
caminho_arquivo = "seguidores.parquet"

# ==========================
# Configuração
# ==========================
s3 = boto3.client('s3')
bucket_name = "arqs-bucket"
file_name = caminho_arquivo


empresas = [
  "brf-sadia-brazil",  
  "grupo-tigre",
  "contaazul",
  "nibo",
  "omie",
  "tiny-capital?trk=public_profile_topcard-current-company",
  "totvs",
  "bluesoft",
  "senior-sistemas",
  "asaasbrasil",
  "pagar-me",
  "nubank",
  "bancodobrasil/",
  "sicooboficial",
  "caixa-economica-federal",
]



for empresa in empresas:
    url = f"https://br.linkedin.com/company/{empresa}"
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, 'html.parser')

    dados = []

    data_hoje = datetime.now().strftime('%d/%m/%Y')
    hora_hoje = datetime.now().strftime('%H:%M:%S')

    empresa = soup.find('h1')
    nicho = soup.find_all('h2')
    seguidores = soup.find_all('h3')
    frase = soup.find_all('h4')

    dados.append({
        "Data":data_hoje,
        "Hora":hora_hoje,
        "Empresa":empresa.get_text(strip=True),
        "Nicho":nicho[0].get_text(strip=True),
        "Seguidores":seguidores[0].get_text(strip=True),
        "Frase":frase[0].get_text(strip=True)
    })

    df = pd.DataFrame(dados) 
    df['Cidade'] = df['Seguidores'].str.split('SC').str[0]
    df['Seguidores'] = df['Seguidores'].str.split('SC').str[-1].str.replace('seguidores','')

    # --- Lógica de Persistência (Verificação e Criação) ---
    # Se o arquivo não existir, criamos o DataFrame final apenas com os dados novos
    if not os.path.exists(caminho_arquivo):
        print(f"O arquivo {caminho_arquivo} não existe. Criando um novo...")
        df_final = df
        
    else:
        # Se o arquivo já existir, lê o histórico para fazer o append
        print(f"Arquivo {caminho_arquivo} encontrado. Lendo dados existentes...")
        try:
            df_existente = pd.read_parquet(caminho_arquivo)

            # Garante que o histórico também tenha a coluna como string para o concat não falhar
            if "Seguidores" in df_existente.columns:
                df_existente["Seguidores"] = df_existente["Seguidores"].astype(
                    str
                )

            df_final = pd.concat([df_existente, df], ignore_index=True)
        except Exception as e:
            # Caso o arquivo existente esteja com o Schema quebrado/incompatível,
            # o script avisa, ignora o arquivo corrompido e cria um novo por cima.
            print(
                f"Erro ao ler o arquivo existente (Schema incompatível): {e}"
            )
            print("Sobrescrevendo com um novo arquivo corrigido...")
            df_final = df

    # Remove a coluna temporária antes de salvar
    if "Seguidores_Raw" in df_final.columns:
        df_final = df_final.drop(columns=["Seguidores_Raw"])

    # Salva o arquivo final (criando ou atualizando)
    df_final.to_parquet(caminho_arquivo, index=False)
    print("Dados salvos com sucesso!")
    print(df_final)

    # Upload para S3
    s3.upload_file(caminho_arquivo, bucket_name, file_name)
    print("Arquivo enviado para S3 com sucesso!")