import os
import json
from datetime import datetime
from dotenv import load_dotenv
from apify_client import ApifyClient

# Se você quiser fazer uma torta de maçã do nada, você precisa, primeiro, inventar o universo.
# - Carl Sagan.

# ====================================================================
# CONFIGURAÇÕES GERAIS
# ====================================================================
load_dotenv()

API_TOKEN = os.getenv("APIFY_API_TOKEN")
IG_USER = os.getenv("IG_USER")
FB_PAGE_URL = os.getenv("FB_PAGE_URL")

if not API_TOKEN:
    raise ValueError("API Token não encontrada! Verifique o arquivo .env.")

client = ApifyClient(API_TOKEN)

# Captura a data e hora exata da coleta
DATA_COLETA = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ====================================================================
# FUNÇÕES DE BUSCA DE PERFIL
# ====================================================================
def obter_metricas_instagram():
    if not IG_USER: 
        return None
        
    print(f"\n[INSTAGRAM] Lendo perfil @{IG_USER}...")
    run = client.actor("apify/instagram-profile-scraper").call(
        run_input={"usernames": [IG_USER]}
    )
    
    # Extrai os dados do dataset
    for item in client.dataset(run["defaultDatasetId"]).iterate_items():
        return {
            "rede_social": "Instagram",
            "usuario": IG_USER,
            "seguidores": item.get("followersCount", 0),
            "seguindo": item.get("followsCount", 0),
            "publicacoes": item.get("postsCount", 0)
        }
    return None

def obter_metricas_facebook():
    if not FB_PAGE_URL: 
        return None
        
    print(f"[FACEBOOK] Lendo página {FB_PAGE_URL}...")
    run = client.actor("apify/facebook-pages-scraper").call(
        run_input={"startUrls": [{"url": FB_PAGE_URL}]}
    )
    
    # Extrai os dados do dataset
    for item in client.dataset(run["defaultDatasetId"]).iterate_items():
        return {
            "rede_social": "Facebook",
            "pagina": item.get("pageName", FB_PAGE_URL),
            "seguidores": item.get("followers", 0),
            "curtidas_da_pagina": item.get("likes", 0)
        }
    return None

if __name__ == "__main__":
    print(f"Iniciando coleta de métricas - {DATA_COLETA}")
    
    metricas_ig = obter_metricas_instagram()
    metricas_fb = obter_metricas_facebook()
    
    # Monta o registro único dessa execução
    registro_atual = {
        "data_coleta": DATA_COLETA,
        "dados": []
    }
    
    if metricas_ig: registro_atual["dados"].append(metricas_ig)
    if metricas_fb: registro_atual["dados"].append(metricas_fb)

    # ====================================================================
    # LÓGICA DE HISTÓRICO (APPEND NO JSON)
    # ====================================================================
    nome_arquivo = "historico_seguidores.json"
    historico = []
    
    # Se o arquivo já existir, carrega o histórico anterior
    if os.path.exists(nome_arquivo):
        with open(nome_arquivo, "r", encoding="utf-8") as f:
            try:
                historico = json.load(f)
            except json.JSONDecodeError:
                historico = [] # Se o arquivo estiver corrompido ou vazio, começa do zero
                
    # Adiciona a coleta de hoje no histórico
    historico.append(registro_atual)
    
    # Salva o arquivo atualizado
    with open(nome_arquivo, "w", encoding="utf-8") as f:
        json.dump(historico, f, ensure_ascii=False, indent=4)
        
    print("\n" + "="*50)
    print(f"[SUCESSO] Métricas salvas! O arquivo '{nome_arquivo}' agora possui {len(historico)} registros.")
    print("="*50)