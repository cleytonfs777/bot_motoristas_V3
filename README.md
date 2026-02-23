# Bot Motorista VTR - CBMMG

Sistema automatizado para cadastro de militares em unidades via terminal s3270, com dashboard de monitoramento em tempo real.

## 📋 Estrutura do Projeto

- **robot/** - Bot de automação s3270
- **api/** - API FastAPI para coleta e disponibilização de métricas
- **dashboard/** - Interface web para monitoramento em tempo real

## 🚀 Iniciando com Docker

O sistema completo pode ser executado via Docker Compose para garantir que todos os componentes estejam funcionando corretamente.

### Pré-requisitos

- Docker e Docker Compose instalados
- Conexão com o terminal remoto s3270
- Credenciais de acesso configuradas no arquivo `.env`

### Configuração

1. Copie o arquivo de exemplo e configure suas variáveis:

```bash
cp .env.example .env
nano .env  # Edite com suas credenciais
```

2. Certifique-se que o arquivo `database.json` está disponível em `robot/`

### Iniciar os Serviços

Use o script de inicialização para gerenciar os serviços:

```bash
./iniciar_docker.sh start
```

O dashboard estará disponível em: http://localhost:8000

### Comandos Úteis

```bash
./iniciar_docker.sh logs robot-c3270  # Ver logs do bot
./iniciar_docker.sh logs api          # Ver logs da API
./iniciar_docker.sh stop              # Parar todos os serviços
./iniciar_docker.sh exec robot-c3270  # Abrir shell no container do bot
```

## 🔍 Monitorando o Processamento

O dashboard mostra em tempo real:

- Taxa de sucesso/erro
- Progresso do processamento
- Timeline de eventos
- Erros detalhados
- Gráficos estatísticos

## 📊 Sistema de Checkpoint

O bot implementa um sistema de checkpoint que permite:

- Retomar processamento após interrupções
- Guardar progresso a cada N militares processados
- Exportar dados periodicamente
- Recuperação automática em caso de falhas

## 🛠️ Troubleshooting

Se encontrar problemas:

1. Verifique os logs: `./iniciar_docker.sh logs`
2. Confirme conexão com terminal s3270
3. Verifique arquivo `database.json`
4. Confira permissões e volumes Docker
5. Reinicie os serviços: `./iniciar_docker.sh restart`