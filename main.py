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


    # ==========================
    # LER PARQUET DO S3
    # ==========================

    try:
        print("Lendo parquet existente no s3... ")

        obj = s3.get_object(
        Bucket=bucket_name,
        Key=file_name
    )  
        df_existente = pd.read_parquet(
            BytesIO(obj['Body'].read())
        )

        df_final = pd.concat(
            [df_existente, df], 
            ignore_index=True)

    except ClientError as e:

        # arquivo ainda não existe
        if e.response['Error']['Code'] == 'NoSuchKey':

            print("Arquivo não existe no S3. Criando novo...")

            df_final = df

        else:
            raise e
    
    # ==========================
    # REMOVE DUPLICIDADE
    # ==========================

    df_final = df_final.drop_duplicates()   

    # ==========================
    # SALVA PARQUET EM MEMÓRIA
    # ==========================

    buffer = BytesIO()

    df_final.to_parquet(
        buffer,
        index=False
    )

    buffer.seek(0)

    # ==========================
    # UPLOAD S3
    # ==========================
    s3.put_object(
        Bucket=bucket_name,
        Key=file_name,
        Body=buffer.getvalue()
)
    print("Parquet atualizado no S3 com sucesso!")
    print(df_final)