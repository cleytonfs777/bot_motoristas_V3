#!/usr/bin/env python3
"""
Teste simples do sistema de logging - demonstra como funciona
"""

import os
import sys
from datetime import datetime

# ==========================================
# SISTEMA DE LOGGING PARA ARQUIVO TXT (versão simplificada)
# ==========================================

class TeeOutput:
    """Classe para duplicar output - tanto para console quanto para arquivo"""
    def __init__(self, file_path):
        self.file_path = file_path
        self.terminal = sys.stdout
        
        # Criar diretório se não existir
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # Abrir arquivo em modo append
        self.log_file = open(file_path, 'a', encoding='utf-8', buffering=1)
        
        # Escrever cabeçalho de sessão
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        separator = "=" * 80
        self.log_file.write(f"\n{separator}\n")
        self.log_file.write(f"🧪 TESTE DO SISTEMA DE LOGGING - {timestamp}\n")
        self.log_file.write(f"{separator}\n\n")
        self.log_file.flush()

    def write(self, message):
        # Escrever no terminal
        self.terminal.write(message)
        
        # Escrever no arquivo com timestamp se for uma linha nova
        if message.strip():  # Só adicionar timestamp para mensagens não vazias
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if message.endswith('\n'):
                formatted_message = f"[{timestamp}] {message}"
            else:
                formatted_message = f"[{timestamp}] {message}"
            self.log_file.write(formatted_message)
        else:
            self.log_file.write(message)
        
        self.log_file.flush()

    def flush(self):
        self.terminal.flush()
        self.log_file.flush()
        
    def close(self):
        if hasattr(self, 'log_file') and not self.log_file.closed:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            separator = "=" * 80
            self.log_file.write(f"\n{separator}\n")
            self.log_file.write(f"🛑 TESTE FINALIZADO - {timestamp}\n")
            self.log_file.write(f"{separator}\n\n")
            self.log_file.close()

# Configurar arquivo de log
LOG_FILE_PATH = os.path.join(os.path.dirname(__file__), 'bot_prints_log.txt')

# Redirecionar stdout para nosso sistema de logging
tee_output = TeeOutput(LOG_FILE_PATH)
sys.stdout = tee_output

def testar_logging():
    """Função de teste para demonstrar o sistema de logging"""
    
    print("=" * 60)
    print("🧪 TESTANDO SISTEMA DE LOGGING")
    print("=" * 60)
    
    # Prints normais
    print("📝 Este é um print normal")
    print("🔍 Verificando funcionamento do sistema...")
    print("✅ Print com emoji funcionando")
    
    # Print multi-linha
    print("""📋 Este é um print
que tem múltiplas
linhas para testar""")
    
    # Print com variáveis
    contador = 42
    nome = "Bot Cadastro"
    print(f"🔢 Contador: {contador}, Nome: {nome}")
    
    # Print com diferentes tipos
    lista = [1, 2, 3, "teste"]
    print(f"📊 Lista de teste: {lista}")
    
    # Simulando um erro (sem quebrar)
    try:
        resultado = 10 / 0
    except Exception as e:
        print(f"⚠️ Erro capturado: {e}")
    
    print("🏁 Teste finalizado!")
    print("=" * 60)
    print(f"📁 Arquivo de log criado em: {LOG_FILE_PATH}")
    print("=" * 60)

if __name__ == "__main__":
    try:
        testar_logging()
    finally:
        # Garantir que o arquivo seja fechado
        tee_output.close()
        sys.stdout = tee_output.terminal
