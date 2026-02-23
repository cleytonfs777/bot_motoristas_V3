"""API de métricas do robô c3270.
Recebe eventos de cadastro, armazena em SQLite e expõe métricas via REST e WebSocket.
"""
from __future__ import annotations

import asyncio
import json
import os
import pathlib
import sqlite3
import time
from typing import Any, Dict, List
import uvicorn

import pandas as pd
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
DB_PATH = pathlib.Path(os.getenv("DB_PATH", "data/events.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Função para ler os dados reais do database.json
def get_real_totals():
    """Lê os totais reais do database.json"""
    try:
        database_path = pathlib.Path("database.json")  # Arquivo montado via volume
        if not database_path.exists():
            # Fallback para valores padrão se arquivo não existir
            return 5000, 142
            
        with open(database_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        total_militares = len(data.get('militares', []))
        total_unidades = len(data.get('unidades', []))
        
        return total_militares, total_unidades
    except Exception as e:
        print(f"Erro ao ler database.json: {e}")
        # Fallback para valores padrão em caso de erro
        return 5000, 142

def get_militar_name_by_cpf(cpf: str) -> str:
    """Busca o nome do militar pelo CPF no database.json"""
    try:
        database_path = pathlib.Path("database.json")
        if not database_path.exists():
            return "Nome não encontrado"
            
        with open(database_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        # Buscar o militar pelo CPF
        for militar in data.get('militares', []):
            if militar.get('CPF') == cpf:
                return militar.get('Nome', 'Nome não encontrado')
                
        return "Nome não encontrado"
    except Exception as e:
        print(f"Erro ao buscar nome do militar: {e}")
        return "Erro ao buscar nome"

# Obter totais reais
TOTAL_MILITARES, TOTAL_UNIDADES = get_real_totals()

# ---------------------------------------------------------------------------
# Inicialização da aplicação FastAPI
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Cadastro Robot Metrics API",
    version="1.0.0",
    description="Recebe eventos do robô c3270 e expõe métricas em tempo‑quase‑real."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS eventos (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                cpf       TEXT NOT NULL,
                unidade   TEXT NOT NULL,
                status    TEXT NOT NULL,
                mensagem  TEXT,
                ts        INTEGER NOT NULL
            )
            """
        )
        db.commit()


init_db()

# ---------------------------------------------------------------------------
# Modelos Pydantic
# ---------------------------------------------------------------------------

class Evento(BaseModel):
    cpf: str
    unidade: str
    status: str  # "sucesso" ou erro_*
    mensagem: str | None = None
    ts: int = int(time.time())

# ---------------------------------------------------------------------------
# Estado de métricas em memória (para resposta rápida)
# ---------------------------------------------------------------------------

_aggregates: Dict[str, Any] = {
    "total_militares": TOTAL_MILITARES,
    "total_unidades": TOTAL_UNIDADES,
    "processamentos_ok": 0,  # Total de processamentos bem-sucedidos (militar+unidade)
    "total_processamentos": 0,  # Total de processamentos tentados
    "total_erros": 0,
    "unidades_ok": 0,
    "tipos_erros": {},  # status -> qtd
    "ultimos_erros": [],  # lista
    "tempo_estimado": "Calculando...",  # Tempo estimado para conclusão
}

# Sets separados para rastrear CPFs únicos e unidades (não serão serializados para JSON)
_militares_processados = set()  # CPFs únicos que tiveram pelo menos um processamento
_unidades_processadas = set()   # Unidades que tiveram pelo menos um sucesso

# Controle de tempo para estimativa
_execution_times = []  # Lista dos últimos 5 tempos de execução
_last_processing_time = None  # Timestamp do último processamento
_estimated_completion_time = "Calculando..."  # Tempo estimado para conclusão


def _calculate_estimated_time():
    """Calcula o tempo estimado baseado nos últimos 5 tempos de execução."""
    global _execution_times, _estimated_completion_time
    
    # Só calcular se temos pelo menos 5 tempos
    if len(_execution_times) < 5:
        _estimated_completion_time = "Calculando..."
        _aggregates["tempo_estimado"] = _estimated_completion_time
        return
    
    # Calcular a média dos últimos 5 tempos (em segundos)
    avg_time_per_process = sum(_execution_times[-5:]) / 5
    
    # Calcular processos pendentes
    total_processed = _aggregates["processamentos_ok"] + _aggregates["total_erros"]
    total_expected = _aggregates["total_militares"] * _aggregates["total_unidades"]
    remaining_processes = max(0, total_expected - total_processed)
    
    if remaining_processes == 0:
        _estimated_completion_time = "Concluído"
    else:
        # Calcular tempo restante em segundos
        estimated_seconds = remaining_processes * avg_time_per_process
        
        # Formatar o tempo
        if estimated_seconds < 60:
            _estimated_completion_time = f"{int(estimated_seconds)}s"
        elif estimated_seconds < 3600:
            minutes = int(estimated_seconds // 60)
            seconds = int(estimated_seconds % 60)
            _estimated_completion_time = f"{minutes}min {seconds}s" if seconds > 0 else f"{minutes}min"
        elif estimated_seconds < 86400:
            hours = int(estimated_seconds // 3600)
            minutes = int((estimated_seconds % 3600) // 60)
            _estimated_completion_time = f"{hours}h {minutes}min" if minutes > 0 else f"{hours}h"
        else:
            days = int(estimated_seconds // 86400)
            hours = int((estimated_seconds % 86400) // 3600)
            _estimated_completion_time = f"{days}d {hours}h" if hours > 0 else f"{days}d"
    
    _aggregates["tempo_estimado"] = _estimated_completion_time


def _update_aggregates(ev: Evento) -> None:
    global _execution_times, _last_processing_time
    
    ag = _aggregates
    ag["total_processamentos"] += 1
    
    # Registrar tempo de execução se não for o primeiro processamento
    current_time = time.time()
    if _last_processing_time is not None:
        execution_time = current_time - _last_processing_time
        _execution_times.append(execution_time)
        
        # Manter apenas os últimos 10 tempos (para ter margem para os últimos 5)
        if len(_execution_times) > 10:
            _execution_times = _execution_times[-10:]
    
    _last_processing_time = current_time
    
    # Adicionar CPF ao set de militares processados (independente de sucesso/erro)
    _militares_processados.add(ev.cpf)
    ag["militares_processados"] = len(_militares_processados)

    # Sucesso ou erro
    if ev.status == "sucesso":
        ag["processamentos_ok"] += 1
        _unidades_processadas.add(ev.unidade)
        ag["unidades_ok"] = len(_unidades_processadas)
    else:
        ag["total_erros"] += 1
        ag["tipos_erros"][ev.status] = ag["tipos_erros"].get(ev.status, 0) + 1
        
        # Buscar o nome do militar pelo CPF
        militar_nome = get_militar_name_by_cpf(ev.cpf)
        
        ag["ultimos_erros"].append(
            {
                "cpf": ev.cpf,  # Manter CPF para uso interno, mas não exibir
                "militar": militar_nome,  # Nome do militar para exibição
                "unidade": ev.unidade,
                "status": ev.status,
                "ts": ev.ts,
            }
        )
        if len(ag["ultimos_erros"]) > 10:
            ag["ultimos_erros"].pop(0)
    
    # Recalcular tempo estimado a cada processamento
    _calculate_estimated_time()


# ---------------------------------------------------------------------------
# Endpoints REST
# ---------------------------------------------------------------------------

@app.get("/")
def test_status():
    return {"status": "OK"}

@app.get("/health")
def health_check():
    """Health check endpoint for Docker"""
    return {"status": "healthy", "timestamp": time.time()}

@app.post("/event", status_code=201)
def registrar_evento(ev: Evento):
    """Recebe um evento de sucesso/erro do robô."""
    with get_db() as db:
        db.execute(
            "INSERT INTO eventos (cpf, unidade, status, mensagem, ts) VALUES (?,?,?,?,?)",
            (ev.cpf, ev.unidade, ev.status, ev.mensagem, ev.ts),
        )
        db.commit()
    _update_aggregates(ev)
    return {"ok": True}


@app.get("/metrics")
def obter_metricas():
    """Retorna as métricas agregadas mais recentes."""
    return _aggregates


@app.get("/export")
def exportar_para_excel():
    """Exporta toda a tabela de eventos para XLSX de forma otimizada."""
    export_path = pathlib.Path("data/export.xlsx")
    export_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with get_db() as db:
            # Primeiro, conta o total de registros
            total_rows = db.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
            
            if total_rows == 0:
                # Se não há dados, cria um arquivo vazio
                pd.DataFrame(columns=['id', 'cpf', 'unidade', 'status', 'mensagem', 'ts']).to_excel(export_path, index=False)
            elif total_rows <= 100000:
                # Para datasets menores, usa abordagem tradicional
                df = pd.read_sql_query("SELECT * FROM eventos ORDER BY id", db)
                df.to_excel(export_path, index=False)
            else:
                # Para datasets grandes, usa processamento por chunks
                chunk_size = 50000
                offset = 0
                
                # Cria um ExcelWriter para escrever em chunks
                with pd.ExcelWriter(export_path, engine='openpyxl') as writer:
                    first_chunk = True
                    
                    while offset < total_rows:
                        query = f"""
                        SELECT * FROM eventos 
                        ORDER BY id 
                        LIMIT {chunk_size} OFFSET {offset}
                        """
                        df_chunk = pd.read_sql_query(query, db)
                        
                        if df_chunk.empty:
                            break
                            
                        # Escreve o chunk no Excel
                        if first_chunk:
                            df_chunk.to_excel(writer, sheet_name='eventos', index=False, startrow=0)
                            first_chunk = False
                        else:
                            # Adiciona dados sem cabeçalho para chunks subsequentes
                            df_chunk.to_excel(writer, sheet_name='eventos', index=False, 
                                             startrow=offset, header=False)
                        
                        offset += chunk_size
                        
                        # Força limpeza de memória
                        del df_chunk
        
        return FileResponse(
            export_path,
            filename="eventos.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar exportação: {str(e)}")


@app.get("/export/csv")
def exportar_para_csv():
    """Exporta toda a tabela de eventos para CSV (mais eficiente para grandes volumes)."""
    export_path = pathlib.Path("data/export.csv")
    export_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with get_db() as db:
            # Para CSV, usa a abordagem de chunk streaming que é mais eficiente
            chunk_size = 100000
            offset = 0
            first_chunk = True
            
            while True:
                query = f"""
                SELECT * FROM eventos 
                ORDER BY id 
                LIMIT {chunk_size} OFFSET {offset}
                """
                df_chunk = pd.read_sql_query(query, db)
                
                if df_chunk.empty:
                    break
                
                # Escreve chunk no CSV
                mode = 'w' if first_chunk else 'a'
                header = first_chunk
                df_chunk.to_csv(export_path, mode=mode, index=False, header=header)
                
                first_chunk = False
                offset += chunk_size
                
                # Limpeza de memória
                del df_chunk
        
        return FileResponse(
            export_path,
            filename="eventos.csv",
            media_type="text/csv",
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar exportação CSV: {str(e)}")

# ---------------------------------------------------------------------------
# WebSocket para streaming ao vivo
# ---------------------------------------------------------------------------

class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active:
            self.active.remove(websocket)

    async def broadcast(self, data):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(data)
            except WebSocketDisconnect:
                dead.append(ws)
        for d in dead:
            self.disconnect(d)


manager = ConnectionManager()



@app.websocket("/ws")
async def websocket_metrics(ws: WebSocket):
    await manager.connect(ws)
    try:
        # Enviar dados iniciais
        await ws.send_json(_aggregates)
        
        while True:
            # Aguardar 5 segundos entre updates (menos agressivo)
            await asyncio.sleep(5)
            
            # Recarregar totais a cada update para refletir mudanças no database.json
            global TOTAL_MILITARES, TOTAL_UNIDADES
            TOTAL_MILITARES, TOTAL_UNIDADES = get_real_totals()
            _aggregates["total_militares"] = TOTAL_MILITARES
            _aggregates["total_unidades"] = TOTAL_UNIDADES
            
            await ws.send_json(_aggregates)
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(ws)
        
        
        
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
