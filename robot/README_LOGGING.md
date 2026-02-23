# 📝 Sistema de Logging do Bot

O bot agora possui um **sistema automático de logging** que captura todos os prints executados e salva em arquivo TXT com timestamps.

## 📋 Arquivos Criados

### 1. `bot_prints_log.txt`
- **Localização**: `/home/ad1429240/bot_motorista_vtr/robot/bot_prints_log.txt`
- **Conteúdo**: Todos os prints do bot com timestamps
- **Formato**: `[YYYY-MM-DD HH:MM:SS] mensagem`

### 2. `bot_logs.txt` (mantido por compatibilidade)
- **Localização**: `/home/ad1429240/bot_motorista_vtr/robot/bot_logs.txt`
- **Conteúdo**: Logs específicos via função `salvar_log()`

## 🚀 Como Funciona

### Automático
Quando você executa o bot (`python main.py`), **TODOS** os prints são automaticamente:
1. Exibidos no console (normal)
2. Salvos no arquivo `bot_prints_log.txt` com timestamp
3. Organizados com cabeçalhos de sessão

### Exemplo de Saída no Arquivo
```
================================================================================
🚀 NOVA SESSÃO DO BOT INICIADA - 2025-08-14 12:09:25
================================================================================

[2025-08-14 12:09:25] 🚀 Iniciando bot...
[2025-08-14 12:09:25] ✅ Conexão com API validada
[2025-08-14 12:09:26] 📊 Resumo: 4 militares x 4 unidades = 16 processamentos
[2025-08-14 12:09:26] 🔄 Processando: 86305441634 - 1401187 (tentativa 1)
[2025-08-14 12:09:27] ✅ Sucesso ao cadastrar: 86305441634 | MARCIO ANTONIO...

================================================================================
🛑 SESSÃO DO BOT FINALIZADA - 2025-08-14 12:15:30
================================================================================
```

## 🔧 Scripts de Monitoramento

### Acompanhar Logs em Tempo Real
```bash
./watch_bot_logs.sh
```
Esse script usa `tail -f` para mostrar os logs em tempo real conforme o bot executa.

### Visualizar Logs Completos
```bash
cat bot_prints_log.txt
```

### Últimas 50 linhas
```bash
tail -50 bot_prints_log.txt
```

### Filtrar Erros
```bash
grep -i "erro\|error\|❌" bot_prints_log.txt
```

### Filtrar Sucessos
```bash
grep -i "sucesso\|✅" bot_prints_log.txt
```

## 📊 Recursos Especiais

### 1. Eventos Importantes
Eventos críticos são destacados com separadores:
```
------------------------------------------------------------
🔥 EVENTO IMPORTANTE: INICIALIZAÇÃO DO BOT
📝 Detalhes: Sistema de automação iniciado
🕒 Timestamp: 2025-08-14 12:09:25
------------------------------------------------------------
```

### 2. Cabeçalhos de Sessão
Cada execução do bot gera um cabeçalho único no arquivo.

### 3. Timestamps Automáticos
Todas as mensagens recebem timestamp automaticamente.

### 4. Limpeza Automática
O arquivo é fechado corretamente mesmo se o bot for interrompido.

## 🗂️ Gerenciamento dos Logs

### Rotação Manual (quando arquivo ficar muito grande)
```bash
# Backup do log atual
mv bot_prints_log.txt bot_prints_log_backup_$(date +%Y%m%d_%H%M%S).txt

# Arquivo será recriado automaticamente na próxima execução
```

### Compactar Logs Antigos
```bash
gzip bot_prints_log_backup_*.txt
```

## 🎯 Vantagens

1. **Zero Configuração**: Funciona automaticamente
2. **Não Invasivo**: Mantém prints normais no console
3. **Histórico Completo**: Todos os prints são preservados
4. **Timestamped**: Cada linha tem data/hora exata
5. **Organizado**: Sessões separadas com cabeçalhos
6. **Compatível**: Mantém sistema anterior de logs

## 📍 Localização dos Arquivos

```
/home/ad1429240/bot_motorista_vtr/robot/
├── main.py                 # Bot principal (com logging integrado)
├── bot_prints_log.txt      # LOG PRINCIPAL - todos os prints
├── bot_logs.txt           # Log específico (função salvar_log)
├── watch_bot_logs.sh      # Script para acompanhar em tempo real
└── test_logging.py        # Teste do sistema de logging
```

## 🚨 Importante

- O arquivo `bot_prints_log.txt` cresce a cada execução
- Monitore o tamanho e faça rotação quando necessário
- Os logs contêm informações sensíveis - mantenha seguro
- Backup regularmente para histórico de execuções
