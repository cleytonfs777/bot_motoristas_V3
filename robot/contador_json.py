import json

def contar_militares():
    """
    Função que acessa o database.json e conta a quantidade de militares.
    
    Returns:
        int: Número de militares no arquivo JSON
    """
    try:
        with open('database.json', 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)
            
        # Conta a quantidade de militares na chave 'militares'
        quantidade_militares = len(dados.get('militares', []))
        
        return quantidade_militares
        
    except FileNotFoundError:
        print("Erro: Arquivo database.json não encontrado.")
        return 0
    except json.JSONDecodeError:
        print("Erro: Formato JSON inválido no arquivo database.json.")
        return 0
    except Exception as e:
        print(f"Erro inesperado: {e}")
        return 0

# Exemplo de uso
if __name__ == "__main__":
    total = contar_militares()
    print(f"Total de militares: {total}")