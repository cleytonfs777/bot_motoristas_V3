# Bot Motorista VTR - Terminal Automation

Bot automatizado para cadastro de militares em unidades do CBMMG. Funciona com automação de terminal s3270 e dashboard em tempo real.

## 🚀 Funcionalidade Principal

**TODOS OS MILITARES EM TODAS AS UNIDADES** - O bot cadastrará automaticamente cada militar em cada unidade. Só não cadastra se houver erro do sistema (CPF inválido, usuário desativado, etc.).

## 📁 Estrutura dos Dados

O arquivo `database.json` deve conter:

```json
{
  "militares": [
    {
      "Nome": "JOÃO SILVA",
      "CPF": "12345678901",
      "CPF_Valido": true
    }
  ],
  "unidades": [
    {
      "Codigo": 1401042,
      "Nome": "1º BATALHÃO"
    }
  ]
}
```

**Resultado:** João será cadastrado no 1º Batalhão (e em todas as outras unidades do arquivo).

## ⚙️ Configuração Rápida

### 1. Configurar ambiente
```bash
cp .env.example .env
nano .env  # Configure suas credenciais
```

### 2. Instalar dependências
```bash
pip install python-dotenv requests psutil
```

### 3. Instalar s3270
```bash
sudo apt-get install x3270-x11  # Ubuntu/Debian
```

## 🚀 Executar Sistema Completo

### Terminal 1 - API:
```bash
cd ../api
pip install fastapi uvicorn pandas openpyxl
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Terminal 2 - Dashboard:
```bash
cd ../dashboard
python -m http.server 3000
```

### Terminal 3 - Bot:
```bash
cd robot
python main.py
```

### Abrir Dashboard:
```
http://localhost:3000
```

## 📊 O que o Bot Faz

1. **Carrega dados** do `database.json`
2. **Conecta com s3270** 
3. **Faz login** no sistema SIAD
4. **Para cada militar:**
   - **Para cada unidade:**
     - Insere código da unidade
     - Insere CPF do militar  
     - Insere código de acesso (910)
     - Confirma cadastro (S)
     - **Só para se der erro**
5. **Envia eventos** para dashboard em tempo real
6. **Exporta dados** a cada 100 militares

## ❌ Tratamento de Erros

O bot **detecta e trata** estes erros automaticamente:

- ✅ **Usuario Desativado** → Reinicia e pula
- ✅ **Digito CPF Invalido** → Reinicia e pula  
- ✅ **Usuario nao Cadastrado** → Reinicia e pula
- ✅ **CPF_Valido: false** → Pula automaticamente

**Todos os erros são registrados no dashboard!**

## 📈 Dashboard em Tempo Real

- 📊 **Progresso visual** (militares processados)
- ✅ **Sucessos e erros** com gráficos
- 📋 **Lista de erros** detalhada
- ⚡ **Velocidade** (processamentos/min)
- 📤 **Exportação** de relatórios Excel
- 🔔 **Timeline** de atividades

## 🔧 Variáveis do .env

```bash
# Sistema s3270
C3270_HOST=192.168.2.1
C3270_PORT=5000

# Login SIAD
MYNUMBER=seu_usuario
MYPASS=sua_senha
SYSTEM=siad

# Bot
LOGIN=seu_login_bot
SENHA=sua_senha_bot

# API
API_BASE_URL=http://localhost:8000
DATABASE_FILE=database.json
```

## ✅ Exemplo de Execução

Quando executar, você verá:

```
🚀 PROCESSAMENTO: Todos militares em todas unidades
   📊 1250 militares carregados
   🏢 142 unidades carregadas  
   ⚡ 177500 cadastros totais a processar

   ✅ MARCIO ANTONIO DE CARVALHO (86305441634) -> 142 unidades
   ✅ IVAN COSTA (50228935687) -> 142 unidades
   
📈 Total de processamentos: 177500

🔄 Processando: 86305441634 - 1401042
✅ Sucesso ao cadastrar: 86305441634 | MARCIO ANTONIO DE CARVALHO na unidade 1401042
```

## 🎯 Resumo

- **Simples**: Sem configurações complexas
- **Automático**: Todos militares em todas unidades  
- **Robusto**: Trata erros automaticamente
- **Visual**: Dashboard em tempo real
- **Completo**: API + Dashboard + Bot integrados

**É só configurar as credenciais e rodar!** 🚀
