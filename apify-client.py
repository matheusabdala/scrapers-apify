import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_TOKEN = os.getenv("APIFY_API_TOKEN")

def consultar_limites_apify():
    url = "https://api.apify.com/v2/users/me/limits"
    headers = {
        "Authorization": f"Bearer {API_TOKEN}"
    }

    resposta = requests.get(url, headers=headers)

    if resposta.status_code == 200:
        dados = resposta.json()["data"]

        # Pega o limite máximo configurado na conta
        limite_maximo = dados["limits"]["maxMonthlyUsageUsd"]

        # Pega o quanto já foi gasto neste ciclo
        uso_atual = dados["current"]["monthlyUsageUsd"]

        # Calcula o crédito restante
        credito_restante = limite_maximo - uso_atual

        print(f"💳 Limite Total da Conta: ${limite_maximo:.4f}")
        print(f"🔥 Uso Atual: ${uso_atual:.4f}")
        print(f"✅ Crédito Disponível: ${credito_restante:.4f}")

        return {
            "limite": limite_maximo,
            "uso": uso_atual,
            "disponivel": credito_restante
        }
    else:
        print("Erro ao consultar a API:", resposta.text)
        return None

if __name__ == "__main__":
    consultar_limites_apify()