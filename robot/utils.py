import json
import os
import pandas as pd
import os
import json

def validar_cpf(cpf: str) -> bool:
    cpf = "".join(filter(str.isdigit, cpf))
    if len(cpf) != 11:
        return False
    if cpf == cpf[0] * 11:
        return False
    # Primeiro dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    digito1 = (soma * 10) % 11
    if digito1 == 10:
        digito1 = 0
    if digito1 != int(cpf[9]):
        return False
    # Segundo dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    digito2 = (soma * 10) % 11
    if digito2 == 10:
        digito2 = 0
    if digito2 != int(cpf[10]):
        return False
    return True

def iniciar_database():
    """Inicia o banco de dados a partir dos arquivos Excel
    """

    # Inicia a leitura dos dados de militares.xlsx e grava em database.json
    parcial_ = os.getcwd()
    militares_file_path = os.path.join(parcial_,"planilhas", "militares.xlsx")
    unidades_file_path = os.path.join(parcial_,"planilhas", "unidades.xlsx")

    df_militares = pd.read_excel(militares_file_path)
    df_unidades = pd.read_excel(unidades_file_path)

    def is_valid_cpf(cpf):
        # Função para validar CPF
        cpf = ''.join(filter(str.isdigit, cpf))
        if len(cpf) != 11:
            return False
        if cpf in [s * 11 for s in "0123456789"]:
            return False
        sum1 = sum(int(cpf[i]) * (10 - i) for i in range(9))
        sum2 = sum(int(cpf[i]) * (11 - i) for i in range(10))
        check1 = (sum1 * 10 % 11) % 10
        check2 = (sum2 * 10 % 11) % 10
        return check1 == int(cpf[9]) and check2 == int(cpf[10])

    militares_data = []
    for index, row in df_militares.iterrows():
        nome = row['Nome']
        cpf = str(row['CPF']).zfill(11)
        is_valid = is_valid_cpf(cpf)
        militares_data.append({'Nome': nome, 'CPF': cpf, 'CPF_Valido': is_valid})

    unidades_data = []
    for index, row in df_unidades.iterrows():
        codigo = row['Codigo']
        nome = row['Nome']
        unidades_data.append({'Codigo': codigo, 'Nome': nome})

    # Cria um dicionário com as chaves "militares" e "unidades"
    database = {
        'militares': militares_data,
        'unidades': unidades_data
    }

    caminho = os.path.join(os.getcwd(),"database.json")
    with open(caminho, 'w', encoding='UTF-8') as json_file:
        json.dump(database, json_file, ensure_ascii=False, indent=2)

def iterar_database():
    caminho = os.path.join(os.getcwd(),"database.json")
    with open(caminho, 'r', encoding='UTF-8') as json_file:
        database = json.load(json_file)
    
    militares = database.get('militares', [])
    unidades = database.get('unidades', [])
    
    for militar in militares:
        yield (militar, unidades)

def retornar_militares_unidades():
    caminho = os.path.join(os.getcwd(),"database.json")
    # retorna o total de objetos da chave militares e o total de objetos da chave unidades do arquivo database.json
    with open(caminho, 'r', encoding='UTF-8') as json_file:
        database = json.load(json_file)
    
    total_militares = len(database.get('militares', []))
    total_unidades = len(database.get('unidades', []))
        
    return total_militares, total_unidades
    
if __name__ == '__main__':
    
    print("📂 Banco de dados iniciado com sucesso!")
    iniciar_database()

    # for militar, unidades in iterar_database():
    #     print(f"Militar: {militar}")
    #     for unidade in unidades:
    #         print(f"  Unidade: {unidade}")