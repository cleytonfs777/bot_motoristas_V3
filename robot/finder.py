import json

def encontrar_posicao_militar(nome_procurado):
    """
    Encontra a posição de um militar na lista do arquivo database.json
    
    Args:
        nome_procurado (str): Nome do militar a ser procurado
    
    Returns:
        int: Posição do militar na lista (índice) ou -1 se não encontrado
    """
    try:
        with open('database.json', 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)
            
        militares = dados.get('militares', [])
        
        for index, militar in enumerate(militares):
            if militar.get('Nome') == nome_procurado:
                return index
                
        return -1  # Não encontrado
        
    except FileNotFoundError:
        print("Arquivo database.json não encontrado")
        return -1
    except json.JSONDecodeError:
        print("Erro ao decodificar o arquivo JSON")
        return -1

# Exemplo de uso
posicao = encontrar_posicao_militar("JAIR PAULO JUNIOR DE A CARVALHO")
if posicao != -1:
    print(f"Militar encontrado na posição: {posicao}")
else:
    print("Militar não encontrado")