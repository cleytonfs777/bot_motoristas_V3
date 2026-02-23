# Dashboard CBMMG - Painel de Cadastro de Militares

Dashboard em tempo real para acompanhar o progresso do bot de cadastro de militares do Corpo de Bombeiros Militar de Minas Gerais.

## 🚨 Características

### ✨ Design
- **Tema CBMMG**: Cores oficiais (vermelho, azul, amarelo)
- **Logo dos Bombeiros**: Símbolo oficial integrado
- **Responsivo**: Funciona em desktop, tablet e mobile
- **Moderno**: Interface clean com animações suaves

### 📊 Métricas em Tempo Real
- **Processamento**: Militares processados vs total
- **Taxa de Sucesso**: Percentual de aprovação
- **Erros**: Contagem e categorização de falhas
- **Unidades**: Cobertura das unidades militares
- **Velocidade**: Processamentos por minuto
- **Tempo Estimado**: Previsão de conclusão

### 📈 Visualizações
- **Gráfico Pizza**: Distribuição sucesso/erro
- **Gráfico Barras**: Tipos de erros
- **Barras de Progresso**: Progresso visual animado
- **Timeline**: Atividades recentes em tempo real

### 🔗 Funcionalidades
- **WebSocket**: Atualizações em tempo real
- **Reconexão Automática**: Se perder conexão
- **Exportação**: Download de relatórios Excel
- **Status do Bot**: Indica se está ativo/inativo
- **Formatação**: CPF mascarado, timestamps locais

## 🚀 Como Usar

### 1. Estrutura de Arquivos
```
dashboard/
├── index.html      # Dashboard principal
├── styles.css      # Estilos customizados CBMMG
└── README.md       # Esta documentação
```

### 2. Executar Dashboard

**Opção 1 - Servidor HTTP Python:**
```bash
cd dashboard
python -m http.server 3000
# Acesse: http://localhost:3000
```

**Opção 2 - Servidor HTTP Node.js:**
```bash
cd dashboard
npx http-server -p 3000
# Acesse: http://localhost:3000
```

**Opção 3 - Servidor Web (Apache/Nginx):**
```bash
# Copie os arquivos para pasta do servidor web
cp -r dashboard/* /var/www/html/
```

### 3. Configurar API
Certifique-se de que a API está rodando:
```bash
cd ../api
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Executar Bot
Em outro terminal:
```bash
cd ../robot
python main.py
```

## 🎨 Personalização

### Cores CBMMG
```css
:root {
  --cbmmg-red: #DC2626;      /* Vermelho oficial */
  --cbmmg-blue: #1E40AF;     /* Azul oficial */
  --cbmmg-yellow: #F59E0B;   /* Amarelo oficial */
  --cbmmg-green: #10B981;    /* Verde para sucessos */
}
```

### Logo dos Bombeiros
O logo é gerado via SVG inline para garantir que sempre carregue:
- **Círculo vermelho** (fundo)
- **Círculo azul** (centro) 
- **Elementos amarelos** (detalhes)
- **Forma branca** (símbolo)

### Responsividade
- **Desktop**: Layout completo com 4 colunas
- **Tablet**: Layout adaptado com 2 colunas
- **Mobile**: Layout single-column otimizado

## 📱 Recursos Avançados

### 🔄 Auto-Reconexão
- Detecta perda de conexão WebSocket
- Reconecta automaticamente a cada 3 segundos
- Mostra status visual de conexão

### 📈 Cálculos em Tempo Real
- **Velocidade**: Processamentos por minuto
- **ETA**: Tempo estimado para conclusão
- **Percentuais**: Taxas de sucesso/erro
- **Progresso**: Barras animadas

### 🎯 Indicadores Visuais
- **Verde**: Sucessos e sistema ativo
- **Vermelho**: Erros e problemas
- **Amarelo**: Avisos e processando
- **Azul**: Informações gerais

### 📋 Tabela de Erros
- **CPF Formatado**: XXX.XXX.XXX-XX
- **Tipos de Erro**: Nomes amigáveis
- **Timestamps**: Formato brasileiro
- **Status Visual**: Ícones coloridos

## 🔧 Configurações

### WebSocket
O dashboard conecta automaticamente em:
```
ws://localhost:8000/ws
```

Se a API estiver em outro host/porta, edite no JavaScript:
```javascript
const ws = new WebSocket('ws://SEU_HOST:SUA_PORTA/ws');
```

### Exportação
Endpoint para download de relatórios:
```
GET /export
```
Retorna arquivo Excel com todos os dados.

## 🐛 Solução de Problemas

### Dashboard não carrega
- Verifique se está servindo via HTTP (não file://)
- Verifique console do navegador para erros

### WebSocket não conecta
- Confirme se API está rodando na porta 8000
- Verifique firewall/proxy
- Teste endpoint: `curl http://localhost:8000/metrics`

### Dados não atualizam
- Verifique se bot está executando
- Confirme se eventos estão sendo enviados para API
- Teste: `curl -X POST http://localhost:8000/event -d '{"cpf":"123","unidade":"001","status":"sucesso"}'`

### Gráficos não aparecem
- Verifique se Chart.js carregou
- Confirme se elementos canvas existem
- Verifique console para erros JavaScript

## 📊 Métricas Disponíveis

| Métrica | Descrição | Fonte |
|---------|-----------|--------|
| Processados | Total de militares processados | WebSocket |
| Sucessos | Cadastros realizados com êxito | WebSocket |
| Erros | Total de falhas no processamento | WebSocket |
| Unidades | Quantidade de unidades cobertas | WebSocket |
| Velocidade | Processamentos por minuto | Calculado |
| ETA | Tempo estimado conclusão | Calculado |
| Taxa Sucesso | Percentual de aprovação | Calculado |

## 🎭 Animações

- **Entrada**: Cards aparecem com fade-in-up
- **Hover**: Cards elevam com sombra
- **Progresso**: Barras animadas com gradiente
- **Conexão**: Pulso indicador de status
- **Carregamento**: Spinner personalizado CBMMG
- **Transições**: Suaves em todos os elementos

## 🌐 Browser Support

- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+
- ❌ Internet Explorer (não suportado)

## 📄 Licença

Este dashboard foi desenvolvido especificamente para o Corpo de Bombeiros Militar de Minas Gerais (CBMMG) e utiliza elementos visuais oficiais da corporação.
