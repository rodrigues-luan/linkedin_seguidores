import requests
from bs4 import BeautifulSoup
from datetime import datetime
import pandas as pd
import boto3

from io import BytesIO
from botocore.exceptions import ClientError

# ==========================
# CONFIG
# ==========================

s3 = boto3.client('s3')

bucket_name = "arqs-bucket"
file_name = "seguidores.parquet"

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

# ==========================
# LAMBDA HANDLER
# ==========================

def lambda_handler(event, context):

    dados = []

    for empresa_slug in empresas:

        try:

            url = f"https://br.linkedin.com/company/{empresa_slug}"

            headers = {
                "User-Agent": "Mozilla/5.0"
            }

            response = requests.get(
                url,
                headers=headers,
                timeout=30
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                'html.parser'
            )

            data_hoje = datetime.now().strftime('%d/%m/%Y')
            hora_hoje = datetime.now().strftime('%H:%M:%S')

            empresa_nome = soup.find('h1')
            nicho = soup.find_all('h2')
            seguidores = soup.find_all('h3')
            frase = soup.find_all('h4')

            # validação
            if not empresa_nome:
                print(f"Empresa não encontrada: {empresa_slug}")
                continue

            dados.append({
                "Data": data_hoje,
                "Hora": hora_hoje,
                "Empresa": empresa_nome.get_text(strip=True),
                "Nicho": nicho[0].get_text(strip=True) if nicho else None,
                "Seguidores": seguidores[0].get_text(strip=True) if seguidores else None,
                "Frase": frase[0].get_text(strip=True) if frase else None
            })

        except Exception as e:

            print(f"Erro empresa {empresa_slug}: {e}")

    # ==========================
    # DATAFRAME NOVO
    # ==========================

    df = pd.DataFrame(dados)

    if df.empty:

        return {
            "statusCode": 400,
            "body": "Nenhum dado coletado"
        }

    # ==========================
    # TRANSFORMAÇÕES
    # ==========================

    df['Cidade'] = (
        df['Seguidores']
        .astype(str)
        .str.split('SC')
        .str[0]
    )

    df['Seguidores'] = (
        df['Seguidores']
        .astype(str)
        .str.split('SC')
        .str[-1]
        .str.replace('seguidores', '', regex=False)
        .str.strip()
    )

    # ==========================
    # LER PARQUET S3
    # ==========================

    try:

        print("Lendo parquet existente no S3...")

        obj = s3.get_object(
            Bucket=bucket_name,
            Key=file_name
        )

        df_existente = pd.read_parquet(
            BytesIO(obj['Body'].read())
        )

        df_final = pd.concat(
            [df_existente, df],
            ignore_index=True
        )

    except ClientError as e:

        if e.response['Error']['Code'] == 'NoSuchKey':

            print("Arquivo não existe. Criando novo.")

            df_final = df

        else:
            raise e

    # ==========================
    # REMOVE DUPLICIDADE
    # ==========================

    df_final = df_final.drop_duplicates()

    # ==========================
    # PARQUET EM MEMÓRIA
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

    return {
        "statusCode": 200,
        "body": f"{len(df_final)} registros processados"
    }