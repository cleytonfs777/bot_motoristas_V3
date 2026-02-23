import os
import re
import socket
import subprocess
import logging
import random
import psutil
import json
import requests
from time import sleep, time
from dotenv import load_dotenv

load_dotenv()

HOST = os.getenv('C3270_HOST', '192.168.2.1')
PORT = int(os.getenv('C3270_PORT', 5000))
USUARIO = os.getenv('MYNUMBER')
SENHA = os.getenv('MYPASS')
INTERVALO = float(os.getenv('ITV_TECLAS', '1'))
SISTEMA = os.getenv('SYSTEM')
EMAIL_ADMIN = os.getenv('EMAIL_USER_ADMIN')

# Variáveis para o bot
LOGIN = os.getenv('MYNUMBER')
SENHA_BOT = os.getenv('MYPASS')
CONTROL_LOOP = True

# Configurações da API para dashboard
API_BASE_URL = os.getenv('API_BASE_URL', 'http://localhost:8000')
DATABASE_FILE = os.getenv('DATABASE_FILE', 'database.json')
CHECKPOINT_FILE = os.getenv('CHECKPOINT_FILE', 'checkpoint.json')

# Configurações de processamento
MAX_RETRIES_PER_MILITAR = int(os.getenv('MAX_RETRIES_PER_MILITAR', '3'))
BATCH_SIZE_EXPORT = int(os.getenv('BATCH_SIZE_EXPORT', '100'))
CHECKPOINT_INTERVAL = int(os.getenv('CHECKPOINT_INTERVAL', '10'))  # Salvar checkpoint a cada N militares


def liberar_porta(porta):
    result = subprocess.run(["lsof", "-t", f"-i:{porta}"], stdout=subprocess.PIPE, text=True)
    for pid in result.stdout.strip().split("\n"):
        if pid.isdigit():
            subprocess.run(["kill", "-9", pid])
            logging.info(f"✔ Porta {porta} liberada (PID {pid})")

def iniciar_s3270(host=HOST, porta=PORT):
    liberar_porta(porta)
    subprocess.Popen(['s3270', f'-scriptport', str(porta), host])
    for _ in range(10):
        try:
            with socket.create_connection(('localhost', porta), timeout=1):
                return
        except:
            sleep(0.5)
    raise ConnectionError(f"❌ Falha ao conectar na porta {porta}")

def send_command(command, porta=PORT):
    with socket.create_connection(('localhost', porta)) as sock:
        sock.sendall((command + '\n').encode())
        result = b''
        while True:
            data = sock.recv(4096)
            if not data or b'ok' in data or b'error' in data:
                result += data
                break
            result += data
        return result.decode(errors='ignore')

# ✅ ADAPTADO PARA FUNCIONAR BEM COM s3270
def get_tela_atual():
    """Captura o conteúdo atual da tela do terminal s3270"""
    try:
        raw = send_command('ReadBuffer(Ascii)')
        
        # Extrair apenas o texto ASCII limpo
        lines = []
        for line in raw.splitlines():
            if line.startswith("data:"):
                # Remove o prefixo "data:" e processa os dados hexadecimais
                hex_data = line[5:].strip()
                
                # Converte dados hex para caracteres
                chars = []
                hex_pairs = re.findall(r'[0-9A-Fa-f]{2}', hex_data)
                
                for hex_pair in hex_pairs:
                    try:
                        byte_val = int(hex_pair, 16)
                        # Converte para caractere se for imprimível, senão usa espaço
                        if 32 <= byte_val <= 126:
                            chars.append(chr(byte_val))
                        else:
                            chars.append(' ')
                    except ValueError:
                        chars.append(' ')
                
                # Agrupa em linhas de 80 caracteres (padrão do terminal 3270)
                line_text = ''.join(chars)
                for i in range(0, len(line_text), 80):
                    screen_line = line_text[i:i+80].rstrip()
                    if screen_line:  # Só adiciona linhas não vazias
                        lines.append(screen_line)
        
        # Limpar caracteres extras (como "B" isolados) e normalizar espaços
        clean_lines = []
        for line in lines:
            # Remove caracteres "B" isolados que aparecem por problemas de codificação
            clean_line = re.sub(r'\s+B\s+', ' ', line)  # Remove "B" com espaços ao redor
            clean_line = re.sub(r'^B\s+', '', clean_line)  # Remove "B" no início da linha
            clean_line = re.sub(r'\s+B$', '', clean_line)  # Remove "B" no final da linha
            clean_line = re.sub(r'\s+', ' ', clean_line)  # Normaliza espaços múltiplos
            clean_line = clean_line.strip()
            
            if clean_line:  # Só adiciona linhas não vazias
                clean_lines.append(clean_line)
        
        # Retorna o texto limpo da tela
        result = '\n'.join(clean_lines)
        return result
        
    except Exception as e:
        print(f"❌ Erro ao capturar tela: {e}")
        return ""

def escrever(texto): 
    """Escreve texto no terminal"""
    send_command(f'String("{texto}")')

def tecla(tecla_nome): 
    """Envia comando de tecla para o terminal"""
    send_command(tecla_nome)

def press(tecla_nome):
    """Função auxiliar para teclas (compatibilidade com código original)"""
    # Mapeamento de teclas do pyautogui para s3270
    tecla_map = {
        'tab': 'Tab',
        'enter': 'Enter',
        'f2': 'Pf(2)',
        'f9': 'Pf(9)'
    }
    tecla_s3270 = tecla_map.get(tecla_nome.lower(), tecla_nome)
    tecla(tecla_s3270)

def short_restart():
    """Função para restart rápido - equivalente ao código original"""
    press('f9')
    sleep(0.3)
    escrever("2")
    sleep(0.3)
    press('enter')

def salvar_checkpoint(militar_index, unidade_index, processed_militares, processed_processamentos):
    """Salva checkpoint do progresso atual"""
    try:
        checkpoint_data = {
            'militar_index': militar_index,
            'unidade_index': unidade_index,
            'processed_militares': processed_militares,
            'processed_processamentos': processed_processamentos,
            'timestamp': time(),
            'status': 'em_progresso'
        }
        
        checkpoint_path = os.path.join(os.path.dirname(__file__), CHECKPOINT_FILE)
        with open(checkpoint_path, 'w', encoding='utf-8') as f:
            json.dump(checkpoint_data, f, indent=2)
        
        print(f"💾 Checkpoint salvo: militar {militar_index}, processamentos {processed_processamentos}")
        
    except Exception as e:
        print(f"⚠️ Erro ao salvar checkpoint: {e}")

def carregar_checkpoint():
    """Carrega checkpoint anterior se existir"""
    try:
        checkpoint_path = os.path.join(os.path.dirname(__file__), CHECKPOINT_FILE)
        if not os.path.exists(checkpoint_path):
            return None
            
        with open(checkpoint_path, 'r', encoding='utf-8') as f:
            checkpoint = json.load(f)
            
        # Validar checkpoint (não muito antigo)
        if time() - checkpoint.get('timestamp', 0) > 86400:  # 24 horas
            print("⏰ Checkpoint muito antigo, iniciando do zero")
            return None
            
        print(f"🔄 Checkpoint encontrado: militar {checkpoint['militar_index']}, processamentos {checkpoint['processed_processamentos']}")
        return checkpoint
        
    except Exception as e:
        print(f"⚠️ Erro ao carregar checkpoint: {e}")
        return None

def limpar_checkpoint():
    """Remove checkpoint após conclusão"""
    try:
        checkpoint_path = os.path.join(os.path.dirname(__file__), CHECKPOINT_FILE)
        if os.path.exists(checkpoint_path):
            os.remove(checkpoint_path)
            print("🗑️ Checkpoint removido após conclusão")
    except Exception as e:
        print(f"⚠️ Erro ao remover checkpoint: {e}")

def salvar_log(mensagem, tipo="info"):
    """Função auxiliar para salvar logs e enviar eventos para API"""
    timestamp = time()
    print(f"[{tipo.upper()}] {mensagem}")
    
    # Aqui você pode implementar salvamento em arquivo se necessário
    # Opcional: salvar em arquivo local também
    with open('bot_logs.txt', 'a', encoding='utf-8') as f:
        f.write(f"[{tipo.upper()}] {timestamp} - {mensagem}\n")

def validar_conexao_api():
    """Valida se a API está respondendo"""
    try:
        response = requests.get(f"{API_BASE_URL}", timeout=5)
        if response.status_code == 200:
            print("✅ Conexão com API validada")
            return True
        else:
            print(f"⚠️ API respondeu com status: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erro na conexão com API: {e}")
        return False

def validar_conexao_terminal():
    """Valida se o terminal s3270 está respondendo"""
    try:
        # Teste simples de comando
        result = send_command('Query(Model)')
        if 'ok' in result.lower() or 'data:' in result.lower():
            print("✅ Conexão com terminal s3270 validada")
            return True
        else:
            print("⚠️ Terminal s3270 não está respondendo adequadamente")
            return False
    except Exception as e:
        print(f"❌ Erro na conexão com terminal: {e}")
        return False

def enviar_evento_api(cpf, unidade, status, mensagem=None):
    """Envia evento para a API do dashboard"""
    try:
        evento = {
            "cpf": cpf,
            "unidade": unidade, 
            "status": status,
            "mensagem": mensagem,
            "ts": int(time())
        }
        
        response = requests.post(f"{API_BASE_URL}/event", json=evento, timeout=5)
        if response.status_code == 201:
            print(f"📡 Evento enviado para API: {cpf} - {status}")
        else:
            print(f"⚠️ Erro ao enviar evento para API: {response.status_code}")
    except Exception as e:
        print(f"❌ Erro na conexão com API: {e}")

def carregar_dados_database():
    """Carrega dados do arquivo database.json"""
    try:
        database_path = os.path.join(os.path.dirname(__file__), DATABASE_FILE)
        if not os.path.exists(database_path):
            print(f"⚠️ Arquivo {DATABASE_FILE} não encontrado")
            return {}
            
        with open(database_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            print(f"✅ Dados carregados do {DATABASE_FILE}")
            return data
    except Exception as e:
        print(f"❌ Erro ao carregar {DATABASE_FILE}: {e}")
        return {}

def iterar_database():
    """Carrega dados do banco - TODOS OS MILITARES EM TODAS AS UNIDADES"""
    data = carregar_dados_database()
    
    if not data:
        print("⚠️ Nenhum dado encontrado no banco")
        return
    
    militares = data.get('militares', [])
    unidades = data.get('unidades', [])
    
    print(f"� PROCESSAMENTO: Todos militares em todas unidades")
    print(f"   📊 {len(militares)} militares carregados")
    print(f"   🏢 {len(unidades)} unidades carregadas")
    print(f"   ⚡ {len(militares) * len(unidades)} cadastros totais a processar")
    print()
    
    # Cada militar será cadastrado em todas as unidades
    resultado = []
    for militar in militares:
        if unidades:
            print(f"   ✅ {militar['Nome']} ({militar['CPF']}) -> {len(unidades)} unidades")
            resultado.append((militar, unidades.copy()))
        else:
            print(f"   ❌ {militar['Nome']} ({militar['CPF']}) -> NENHUMA unidade disponível")
    
    print(f"\n📈 Total de processamentos: {sum(len(unidades_mil) for _, unidades_mil in resultado)}")
    return resultado

def retornar_militares_unidades():
    """Retorna total de militares e processamentos"""
    data = carregar_dados_database()
    
    if not data:
        return 0, 0
    
    militares = data.get('militares', [])
    unidades = data.get('unidades', [])
    
    total_militares = len(militares)
    total_processamentos = len(militares) * len(unidades)  # Cada militar em cada unidade
    
    print(f"📊 Resumo: {total_militares} militares x {len(unidades)} unidades = {total_processamentos} processamentos")
    return total_militares, total_processamentos

def simulate_selection(text, identificacao, uni_pross):
    """Simula seleção baseada no conteúdo da tela - adaptado para s3270"""
    try:
        print(f"📋 Analisando tela para {identificacao} na unidade {uni_pross}")
        
        # Lista fixa de códigos desejados
        desired_codes = {"91001", "91002", "91003", "91004", "91005", "91007"}
        
        # Padrão para capturar os códigos das opções (adaptado para s3270)
        pattern = r'\(\s*[A-Za-z]*\s*\)\s*(\d+)\s*-\s*(.+)'

        # Extrai apenas as linhas que contêm opções de perfis
        lines = text.splitlines()
        option_lines = [line for line in lines if re.search(pattern, line)]
        
        lista_ft = []
        qtd_inter = len(option_lines)
        
        if not option_lines:
            print("❌ Nenhuma opção encontrada.")
            return False

        print(f"✅ Encontradas {qtd_inter} opções de perfil.")
        print("🎯 Foque na janela de destino. Iniciando em 0.5 segundos...")
        sleep(0.5)

        # Ajuste: inicia no primeiro campo (sem pressionar seta para baixo inicialmente)
        for i, line in enumerate(option_lines):
            resultado = any(palavra in line for palavra in desired_codes)
            lista_ft.append(resultado)
            print(f"Perfil {i+1}: {line.strip()} -> {'✅ SELECIONAR' if resultado else '⏭️ PULAR'}")

        print("🔄 Simulação concluída. Executando marcações...")
        
        # # Navegar até a primeira opção de perfil
        # send_command('Home')
        # sleep(0.1)
        
        # # Navegar até aproximadamente onde ficam os perfis (14 tabs baseado nos testes)
        # for _ in range(14):
        #     send_command('Tab')
        #     sleep(0.05)
        
        # Processar cada opção
        perfis_marcados = 0
        for i, snt in enumerate(lista_ft):
            if snt:
                send_command('String("X")')
                perfis_marcados += 1
                print(f"✅ Perfil {i+1} marcado com X (total: {perfis_marcados})")
            else:
                print(f"⏭️ Pulando perfil {i+1}")
            
                # SEMPRE mover para próximo campo (exceto no último)
                if i < len(lista_ft) - 1:
                    send_command('Tab')
                    sleep(0.2)
        
        if any(lista_ft):
            salvar_log(f"Usuário cadastrado com sucesso: {identificacao} - {uni_pross}", "sucesso")
            print(f"✅ Processamento concluído: {perfis_marcados} perfis selecionados")
            return True
        else:
            salvar_log(f"Não foi necessário cadastrar nenhum perfil: {identificacao} - {uni_pross}", "sucesso")
            return True
            
    except Exception as e:
        salvar_log(f"Falha ao processar seleção: {identificacao} - {uni_pross} - Erro: {e}", "erro")
        print(f"❌ Erro na seleção: {e}")
        return False


def export_militar_data():
    """Exporta dados processados via API"""
    try:
        print("📊 Exportando dados militares via API...")
        
        # Fazer request para endpoint de exportação CSV da API
        response = requests.get(f"{API_BASE_URL}/export/csv", timeout=30)
        
        if response.status_code == 200:
            # Salvar o arquivo CSV localmente
            export_filename = f"export_militares_{int(time())}.csv"
            with open(export_filename, 'wb') as f:
                f.write(response.content)
            print(f"✅ Dados exportados para: {export_filename}")
        else:
            print(f"❌ Erro na exportação: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Erro na exportação: {e}")


def clear_all_data():
    """Limpa dados processados (placeholder - pode implementar limpeza de cache local)"""
    print("🧹 Limpando dados processados...")
    # Aqui você pode implementar limpeza de dados temporários se necessário
    # Por exemplo, limpar cache local, logs antigos, etc.
    print("✅ Dados limpos!")


def login_terminal():
    try:
        """Login no terminal SIAD"""
        escrever(SISTEMA)
        sleep(INTERVALO)
        tecla("Tab")

        escrever(USUARIO)
        sleep(INTERVALO)
        tecla("Tab")

        escrever(SENHA)
        sleep(INTERVALO)
        tecla("Enter")
        sleep(2)

        tentativas = 0
        max_tentativas = 10

        while tentativas < max_tentativas:
            tela = get_tela_atual()
            print("📺 Tela capturada:")
            print(tela.lower())

            if "senha expirada" in tela.lower():
                nova = gerar_nova_senha()
                escrever(SENHA)
                sleep(INTERVALO)
                tecla("Tab")
                escrever(nova)
                sleep(INTERVALO)
                tecla("Enter")
                escrever(nova)
                sleep(INTERVALO)
                tecla("Enter")
                print(f"🔐 Senha atualizada para: {nova}")
                break

            elif "logon executado com sucesso" in tela.lower():
                escrever(SISTEMA)
                # Para entrar no sistema
                tecla("Enter")
                # Confirmar proximo passo
                sleep(INTERVALO)
                tecla("Enter")
                return

            else:
                print("↪️ Tela não reconhecida, tentando novamente")
                sleep(INTERVALO)
                tecla("Enter")
                tentativas += 1
                sleep(1)
        raise Exception("❌ Falha no login após várias tentativas")
    except Exception as e:
        print(f"❌ Erro no login do terminal: {e}")
        raise e

def login_bot():
    escrever(SISTEMA)
    sleep(INTERVALO)
    tecla("Tab")

    escrever(USUARIO)
    sleep(INTERVALO)
    tecla("Tab")

    escrever(SENHA)
    sleep(INTERVALO)
    tecla("Enter")
    sleep(2)

    tentativas = 0
    max_tentativas = 10

    while tentativas < max_tentativas:
        
        tela = get_tela_atual()
        print("📺 Primeira Tela para analise:")  # For debugging purposes
        print(tela.lower())
        print("ogon executado com sucesso" in tela.lower())

        if "senha expirada" in tela.lower():
            print(f"🔐 Senha expirada!!")
            break

        elif "ogon executado com sucesso" in tela.lower():
            escrever(SISTEMA)
            # Para entrar no sisstema
            tecla("Enter")
            # Confirmar proximo passo
            sleep(INTERVALO)
            tecla("Enter")
            break
            return

        else:
            print("↪️ Tela não reconhecida, tentando novamente")
            tentativas += 1
            tecla("Enter")
            sleep(INTERVALO)


def configurar_sistema_inicial():
    """Configuração inicial do sistema após login"""
    # INSERINDO UNIDADE PROCESSADORA
    escrever('1401042')
    sleep(0.2)
    press('enter')
    sleep(0.2)
    press('enter')

    # Seleciona Orgao/Entidade
    escrever('X')
    sleep(0.2)
    press('enter')
    sleep(0.2)

    # Seleciona Autoriza Acesso para Usuario
    escrever('8')
    sleep(0.2)
    press('enter')
    sleep(0.2)

    # Seleciona Autoriza Acesso para Usuario
    escrever('2')
    sleep(0.2)
    press('enter')
    sleep(1)
    
    # Garantir que estamos na tela correta antes de processar militares
    print("🔧 Configuração inicial concluída - verificando estado da tela...")
    print(get_tela_atual())


def processar_militar_unidade(militar, unidade, tentativa=1):
    """Processa um militar em uma unidade específica com retry logic"""
    militar_cpf = militar['CPF']
    unity_code = str(unidade['Codigo'])  # Converter para string
    
    print(f"🔄 Processando: {militar_cpf} - {unity_code} (tentativa {tentativa})")
    
    try:
        sleep(0.2)
        
        # Verificar estado inicial da tela
        print("Tela de Debbug: Antes de inserir a unidade:")
        print(get_tela_atual())
        
        # Navegar para o campo correto "Unidade Administrativa"
        # Usar Home para ir ao início e depois Tab para navegar até o campo correto
        send_command('Home')
        sleep(0.1)
        
        # Navegar para o campo "Unidade Administrativa" (normalmente o segundo campo)
        send_command('Tab')  # Campo Unidade Administrativa
        sleep(0.1)
        
        # Limpar o campo antes de inserir
        send_command('DeleteField')  # Limpa o campo atual
        sleep(0.1)
        
        # Inserir a unidade administrativa
        escrever(unity_code)
        sleep(0.2)
        press('enter')
        sleep(0.5)
        
        print("Tela de Debbug: Depois de inserir a unidade e dar enter:")
        print(get_tela_atual())
        
        # Navegar para o campo CPF
        send_command('Tab')  # Campo CPF
        sleep(0.1)
        
        # Inserir o CPF do militar
        escrever(militar_cpf)
        sleep(0.2)
        press('enter')
        sleep(0.2)
        
        # Verificar erros na tela
        erro_cpf = get_tela_atual()
        
        print("Tela de Debbug: Depois que verificar status de CPF:")
        print(get_tela_atual())
        
        # Tratamento específico de erros conhecidos
        if "Usuario Desativado" in erro_cpf:
            short_restart()
            mensagem = f"Erro ao realizar Cadastro do usuario (Usuario Desativado): {militar_cpf} | {militar['Nome']} | Usuario Desativado"
            salvar_log(mensagem, "erro")
            enviar_evento_api(militar_cpf, unity_code, "erro_usuario_desativado", mensagem)
            return "skip_militar"  # Código especial para pular para próximo militar
            
        if "Digito CPF Invalido" in erro_cpf:
            short_restart()
            mensagem = f"Erro ao realizar Cadastro do usuario (CPF Inválido): {militar_cpf} | {militar['Nome']} | CPF Inválido"
            salvar_log(mensagem, "erro")
            enviar_evento_api(militar_cpf, unity_code, "erro_cpf_invalido", mensagem)
            return "skip_militar"  # Código especial para pular para próximo militar
            
        if "Usuario nao Cadastrado" in erro_cpf:
            short_restart()
            mensagem = f"Erro ao realizar Cadastro do usuario (Usuario nao Cadastrado): {militar_cpf} | {militar['Nome']} | Usuario nao Cadastrado"
            salvar_log(mensagem, "erro")
            enviar_evento_api(militar_cpf, unity_code, "erro_usuario_nao_cadastrado", mensagem)
            return "skip_militar"  # Código especial para pular para próximo militar

        # Navegar para o campo Módulo
        send_command('Tab')  # Campo Módulo
        sleep(0.1)
        
        # Insere o código de acesso
        escrever('910')
        sleep(0.2)
        press('enter')
        sleep(0.2)
        press('enter')
        

        clipboard_content = get_tela_atual()

        print("📋Tela de Debbug:  Verificando tela de marcação de perfis...")
        print(clipboard_content)

        hastrue = simulate_selection(clipboard_content, militar_cpf, unity_code)
        
        print("📋Tela de Debug: Verificando tela depois da marcação de perfis...")
        print(get_tela_atual())

        sleep(0.2) # Aguardar 0.2 segundos para verificar se funcionou

        if hastrue:
            # Confirmação de inclusão:
            press('enter')
            sleep(0.2)
            escrever("S")
            sleep(0.2)
            press('enter')
            mensagem = f"Sucesso ao cadastrar: {militar_cpf} | {militar['Nome']} na unidade {unity_code}"
            salvar_log(mensagem, "success")
            enviar_evento_api(militar_cpf, unity_code, "sucesso", mensagem)
        else:
            mensagem = f"Erro de Unidade: {militar_cpf} | {militar['Nome']} na unidade {unity_code}"
            salvar_log(mensagem, "warning")
            enviar_evento_api(militar_cpf, unity_code, "erro_cancelado", mensagem)

        # Muda para o próximo militar
        press('f2')
        return True
        
    except Exception as e:
        error_msg = f"Erro no processamento {militar_cpf} - {unity_code}: {e}"
        salvar_log(error_msg, "erro")
        
        # Tentar recovery se não for a última tentativa
        if tentativa < MAX_RETRIES_PER_MILITAR:
            print(f"🔄 Tentando recovery... tentativa {tentativa + 1}")
            sleep(2)  # Aguardar um pouco antes do retry
            
            try:
                # Tentar restart rápido
                short_restart()
                sleep(1)
                return processar_militar_unidade(militar, unidade, tentativa + 1)
            except:
                pass
        
        # Enviar evento de erro crítico
        enviar_evento_api(militar_cpf, unity_code, "erro_critico", error_msg)
        return False


def executar_bot():
    """Função principal do bot com checkpoint e recovery"""
    if not CONTROL_LOOP:
        print("⚠️ CONTROL_LOOP está desabilitado")
        return

    print("🚀 Iniciando bot...")
    
    # Validar conexões antes de começar
    if not validar_conexao_api():
        print("⚠️ Continuando sem API (modo offline)")
    
    # Obter dados do banco
    lista_dados = list(iterar_database())

    if not lista_dados:
        print("⚠️ Nenhum dado encontrado no banco")
        return

    # Carregar checkpoint se existir
    checkpoint = carregar_checkpoint()
    start_militar_index = checkpoint['militar_index'] if checkpoint else 0
    start_unidade_index = checkpoint['unidade_index'] if checkpoint else 0
    processed_militares = checkpoint['processed_militares'] if checkpoint else 0
    processed_processamentos = checkpoint['processed_processamentos'] if checkpoint else 0
    processed_militares_export = processed_militares % BATCH_SIZE_EXPORT

    if checkpoint:
        print(f"🔄 Retomando do checkpoint: militar {start_militar_index}, processamentos {processed_processamentos}")

    try:
        # Inicializar conexão s3270
        iniciar_s3270()
        sleep(1)  # Aguardar inicialização
        
        if not validar_conexao_terminal():
            raise ConnectionError("Terminal s3270 não está respondendo")

        # Fazer login no sistema
        login_bot()
        
        # Configurar sistema inicial
        configurar_sistema_inicial()

        sleep(4)

        # Obter totais
        total_militares, total_processamentos = retornar_militares_unidades()
        
        print(f"📊 Total de Processamentos: {total_processamentos}")
        print(f"📊 Total de Militares: {total_militares}")
        print(f"🔄 Iniciando do militar {start_militar_index + 1}/{len(lista_dados)}")

        start_time = time()

        # Loop principal de processamento
        for militar_index, (militar, unidades) in enumerate(lista_dados[start_militar_index:], start_militar_index):
            processed_militares += 1
            processed_militares_export += 1
            militar_start_time = time()
            
            # Determinar índice inicial da unidade
            unidade_start_index = start_unidade_index if militar_index == start_militar_index else 0
            
            # Flag para controlar se deve pular para próximo militar
            skip_to_next_militar = False
            
            for unidade_index, unidade in enumerate(unidades[unidade_start_index:], unidade_start_index):
                processed_processamentos += 1
                unidade_start_time = time()
                
                # Verificar CPF válido
                if not militar.get('CPF_Valido', True):
                    salvar_log(f"Falha de CPF inválido: {militar['CPF']} | {militar['Nome']} | CPF Inválido", "erro")
                    enviar_evento_api(militar['CPF'], str(unidade['Codigo']), "erro_cpf_invalido", f"CPF {militar['CPF']} marcado como inválido no banco de dados")
                    skip_to_next_militar = True
                    break  # Pular para próximo militar se CPF inválido
                
                # Processar militar na unidade
                result = processar_militar_unidade(militar, unidade)
                
                # Verificar se deve pular para próximo militar
                if result == "skip_militar":
                    print(f"⏭️ Pulando militar {militar['CPF']} para próximo militar devido a erro crítico")
                    skip_to_next_militar = True
                    break  # Sair do loop de unidades e ir para próximo militar
                elif not result:
                    print(f"⚠️ Falha no processamento de {militar['CPF']} na unidade {unidade['Codigo']}")
                
                # Exibir progresso
                percent_complete = (processed_processamentos / total_processamentos) * 100 if total_processamentos > 0 else 0
                print(f"📈 Progresso: {processed_processamentos}/{total_processamentos} processamentos ({percent_complete:.2f}%)")

                # Medir tempo gasto para processar unidade
                unidade_time = time() - unidade_start_time
                print(f"⏱️ Tempo para processar unidade {unidade['Codigo']}: {unidade_time:.2f} segundos")
            
            # Log de controle para debug
            if skip_to_next_militar:
                print(f"✅ Militar {militar['CPF']} pulado devido a erro crítico. Passando para próximo.")
            else:
                print(f"✅ Processamento do militar {militar['CPF']} concluído em todas as unidades.")
            
            # Salvar checkpoint a cada CHECKPOINT_INTERVAL militares
            if processed_militares % CHECKPOINT_INTERVAL == 0:
                salvar_checkpoint(militar_index + 1, 0, processed_militares, processed_processamentos)
                
            # Medir tempo gasto para processar militar
            militar_time = time() - militar_start_time
            print(f"⏱️ Tempo para processar militar {militar['CPF']}: {militar_time:.2f} segundos")
            
            # Exportar dados a cada BATCH_SIZE_EXPORT militares
            if processed_militares_export >= BATCH_SIZE_EXPORT:
                print(f"📤 Chegamos a {processed_militares_export}. Fazendo exportação!")
                export_militar_data()
                clear_all_data()
                processed_militares_export = 0
            
            # Reset do índice da unidade para próximo militar
            start_unidade_index = 0

        print("✅ Processamento concluído!")
        limpar_checkpoint()
        
        # Exportação final
        if processed_militares_export > 0:
            print("📤 Fazendo exportação final!")
            export_militar_data()
        
    except KeyboardInterrupt:
        print("\n⏹️ Processamento interrompido pelo usuário")
        salvar_checkpoint(militar_index if 'militar_index' in locals() else 0, 
                         unidade_index if 'unidade_index' in locals() else 0, 
                         processed_militares, processed_processamentos)
        salvar_log("Processamento interrompido pelo usuário", "warning")
        
    except Exception as e:
        print(f"❌ Erro durante execução do bot: {e}")
        salvar_checkpoint(militar_index if 'militar_index' in locals() else 0, 
                         unidade_index if 'unidade_index' in locals() else 0, 
                         processed_militares, processed_processamentos)
        salvar_log(f"Erro crítico: {e}", "erro")
        raise


def main():
    """Função principal - executa o bot automaticamente"""
    try:
        print("🤖 Bot Motorista VTR - Iniciando processamento automático...")
        print("🔍 Buscando militares para processamento...")
        
        # Executar bot automaticamente
        executar_bot()

    except Exception as e:
        print(f"❌ Erro: {e}")
        salvar_log(f"Erro na função main: {e}", "erro")


if __name__ == "__main__":
    main()
