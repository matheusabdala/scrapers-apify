import os
import json
from dotenv import load_dotenv
from apify_client import ApifyClient

# Não existem métodos fáceis para resolver problemas difíceis.
# - René Descartes.

# ====================================================================
# CONFIGURAÇÕES GERAIS
# ====================================================================
load_dotenv()

API_TOKEN = os.getenv("APIFY_API_TOKEN")
IG_USER = os.getenv("IG_USER")
FB_PAGE_URL = os.getenv("FB_PAGE_URL")
QTD_POSTS = 2
LIMITE_COMENTARIOS_POR_POST = 5

if not API_TOKEN:
    raise ValueError("API Token não encontrada! Verifique o arquivo .env.")

client = ApifyClient(API_TOKEN)

# ====================================================================
# FUNÇÃO DE ESTRUTURAÇÃO DO JSON
# ====================================================================
def processar_e_agrupar_comentarios(itens_brutos, rede_social, metadados_posts):
    posts_dict = {}

    for item in itens_brutos:
        post_url = item.get("postUrl")
        if not post_url:
            continue
            
        if post_url not in posts_dict:
            meta = metadados_posts.get(post_url, {})
            
            posts_dict[post_url] = {
                "post_url": post_url,
                "rede_social": rede_social,
                "likes_do_post": meta.get("likes", 0),
                "legenda_do_post": meta.get("legenda", ""),
                "comentarios_principais": {},
                "respostas_soltas": []
            }
            
        cid = item.get("id")
        texto = item.get("text") or item.get("message") or ""
        autor = item.get("ownerUsername") or item.get("authorName") or item.get("profileName") or "usuario"
        data = item.get("timestamp") or item.get("date")
        
        comentario_obj = {
            "id": cid,
            "autor": autor,
            "texto": texto,
            "data": data,
            "respostas": []
        }
        
        parent_id = item.get("parentId") or item.get("replyToCommentId")
        
        if parent_id:
            if parent_id in posts_dict[post_url]["comentarios_principais"]:
                posts_dict[post_url]["comentarios_principais"][parent_id]["respostas"].append(comentario_obj)
            else:
                posts_dict[post_url]["respostas_soltas"].append({"parent_id": parent_id, "obj": comentario_obj})
        else:
            posts_dict[post_url]["comentarios_principais"][cid] = comentario_obj
            respostas_embutidas = item.get("latestReplies") or item.get("childComments") or []
            for rep in respostas_embutidas:
                posts_dict[post_url]["comentarios_principais"][cid]["respostas"].append({
                    "id": rep.get("id"),
                    "autor": rep.get("ownerUsername") or rep.get("authorName") or "usuario",
                    "texto": rep.get("text") or rep.get("message"),
                    "data": rep.get("timestamp") or rep.get("date"),
                    "respostas": []
                })

    for p_url, p_data in posts_dict.items():
        for pendente in p_data["respostas_soltas"]:
            pid = pendente["parent_id"]
            if pid in p_data["comentarios_principais"]:
                p_data["comentarios_principais"][pid]["respostas"].append(pendente["obj"])

    lista_posts_estruturados = []
    for p_url, p_data in posts_dict.items():
        lista_posts_estruturados.append({
            "post_url": p_data["post_url"],
            "rede_social": p_data["rede_social"],
            "likes_do_post": p_data["likes_do_post"],
            "legenda_do_post": p_data["legenda_do_post"],
            "total_comentarios_raiz": len(p_data["comentarios_principais"]),
            "comentarios": list(p_data["comentarios_principais"].values())
        })
        
    return lista_posts_estruturados

# ====================================================================
# FUNÇÕES DE BUSCA
# ====================================================================
def buscar_instagram():
    if not IG_USER: return []
    print(f"\n[INSTAGRAM] Extraindo posts de @{IG_USER}...")
    run_posts = client.actor("apify/instagram-scraper").call(
        run_input={"directUrls": [f"https://www.instagram.com/{IG_USER}/"], "resultsType": "posts", "resultsLimit": QTD_POSTS}
    )
    
    metadados = {}
    for item in client.dataset(run_posts["defaultDatasetId"]).iterate_items():
        url = item.get("url")
        if url:
            metadados[url] = {
                "likes": item.get("likesCount", 0),
                "legenda": item.get("caption", "")
            }
            
    links = list(metadados.keys())
    if not links: return []
    
    print(f"[INSTAGRAM] Extraindo comentários...")
    run_coms = client.actor("apify/instagram-comment-scraper").call(
        run_input={"directUrls": links, "resultsLimit": LIMITE_COMENTARIOS_POR_POST, "includeNestedComments": True}
    )
    itens_brutos = list(client.dataset(run_coms["defaultDatasetId"]).iterate_items())
    
    return processar_e_agrupar_comentarios(itens_brutos, "Instagram", metadados)

def buscar_facebook():
    if not FB_PAGE_URL: return []
    print(f"\n[FACEBOOK] Extraindo posts da página...")
    run_posts = client.actor("apify/facebook-posts-scraper").call(
        run_input={"startUrls": [{"url": FB_PAGE_URL}], "resultsLimit": QTD_POSTS}
    )
    
    metadados = {}
    for item in client.dataset(run_posts["defaultDatasetId"]).iterate_items():
        url = item.get("url")
        if url:
            metadados[url] = {
                "likes": item.get("likes", 0),
                "legenda": item.get("text", "")
            }
            
    links = list(metadados.keys())
    if not links: return []

    print(f"[FACEBOOK] Extraindo comentários...")
    run_coms = client.actor("apify/facebook-comments-scraper").call(
        run_input={"startUrls": [{"url": link} for link in links], "resultsLimit": LIMITE_COMENTARIOS_POR_POST, "includeNestedComments": True}
    )
    itens_brutos = list(client.dataset(run_coms["defaultDatasetId"]).iterate_items())
    
    return processar_e_agrupar_comentarios(itens_brutos, "Facebook", metadados)

if __name__ == "__main__":
    print("Iniciando varredura unificada...")
    
    dados_instagram = buscar_instagram()
    dados_facebook = buscar_facebook()
    
    painel_unificado = dados_instagram + dados_facebook
    
    # Define o nome do arquivo
    nome_arquivo = "comentarios_extraidos.json"
    
    # Salva o arquivo fisicamente na raiz do projeto
    with open(nome_arquivo, "w", encoding="utf-8") as f:
        json.dump(painel_unificado, f, ensure_ascii=False, indent=4)
    
    print("\n" + "="*50)
    print(f"[SUCESSO] Dados salvos no arquivo '{nome_arquivo}' na raiz do projeto.")
    print("="*50)