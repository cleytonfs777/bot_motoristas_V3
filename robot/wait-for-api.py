#!/usr/bin/env python3
"""
Script para aguardar a API ficar online antes de iniciar o bot
"""
import time
import requests
import sys
import os

API_URL = os.getenv('API_BASE_URL', 'http://api:8000')
MAX_RETRIES = 60  # 5 minutos (60 tentativas x 5 segundos)
RETRY_DELAY = 5  # segundos

def wait_for_api():
    """Aguarda a API ficar online"""
    print(f"🔄 Aguardando API em {API_URL} ficar online...")
    
    # Configurar requests para não usar proxy para conexões internas
    proxies = {
        'http': None,
        'https': None
    }
    
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            print(f"Tentativa {attempt}/{MAX_RETRIES}: Verificando API...")
            
            response = requests.get(f"{API_URL}/", timeout=5, proxies=proxies)
            
            if response.status_code == 200:
                print("✅ API está online e respondendo!")
                return True
                
            else:
                print(f"⚠️ API respondeu com status {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Erro na conexão: {e}")
        
        if attempt < MAX_RETRIES:
            print(f"⏱️ Aguardando {RETRY_DELAY} segundos antes da próxima tentativa...")
            time.sleep(RETRY_DELAY)
    
    print("❌ API não ficou online dentro do tempo limite!")
    return False

if __name__ == "__main__":
    if wait_for_api():
        print("🚀 Iniciando o bot...")
        # Importa e executa o main do bot
        try:
            import main
            main.main()
        except Exception as e:
            print(f"❌ Erro ao executar o bot: {e}")
            sys.exit(1)
    else:
        print("💥 Falha ao aguardar API - encerrando container")
        sys.exit(1)
