from fastapi import FastAPI, HTTPException, Security, Depends, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.security.api_key import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from agent import MultiAgentSystem
from database import get_db, init_db, CoreValue, PlanHistory
from contextlib import asynccontextmanager
import os
import json

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="Chrono-Cognitive Life Engine - Multi Agent API", lifespan=lifespan)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent_system = MultiAgentSystem()

API_KEY_NAME = "X-API-KEY"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

def verify_api_key(api_key: str = Depends(api_key_header)):
    if api_key != "benim-ozel-api-keyim":
        raise HTTPException(status_code=403, detail="Yetkisiz Erişim: Geçersiz API Key")
    return api_key

@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "message": "Chrono-Cognitive Engine çalışıyor."}

class TaskRequest(BaseModel):
    tasks: str
    energy_level: int

@app.post("/api/v1/plan", dependencies=[Depends(verify_api_key)])
def create_planning(request: TaskRequest, db: Session = Depends(get_db)):
    try:
        # RAG - Context Injection
        core_values_records = db.query(CoreValue).all()
        core_values_text = ", ".join([f"{v.name} ({v.description})" for v in core_values_records])
        
        # Multi-Agent Orkestrasyonunu Başlat (LangGraph)
        final_state = agent_system.run_multi_agent(
            tasks_text=request.tasks,
            core_values=core_values_text,
            energy_level=request.energy_level
        )
        
        # Save to PlanHistory
        plan_record = PlanHistory(
            plan_data=json.dumps({
                "tasks": request.tasks,
                "energy_level": request.energy_level,
                "analysis": final_state.get("analysis"),
                "schedule": final_state.get("schedule"),
                "calendar_status": final_state.get("calendar_status"),
                "motivation_message": final_state.get("motivation_message")
            }, ensure_ascii=False)
        )
        db.add(plan_record)
        db.commit()
        
        return {
            "motivation_message": final_state.get("motivation_message"),
            "analysis": final_state.get("analysis"),
            "schedule": final_state.get("schedule"),
            "calendar_status": final_state.get("calendar_status"),
            "logs": final_state.get("logs")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws/plan")
async def websocket_endpoint(websocket: WebSocket, db: Session = Depends(get_db)):
    await websocket.accept()
    try:
        data = await websocket.receive_json()
        api_key = data.get("api_key")
        if api_key != "benim-ozel-api-keyim":
            await websocket.send_json({"type": "error", "message": "Yetkisiz Erişim: Geçersiz API Key"})
            await websocket.close()
            return
            
        tasks = data.get("tasks")
        energy_level = data.get("energy_level")
        
        core_values_records = db.query(CoreValue).all()
        core_values_text = ", ".join([f"{v.name} ({v.description})" for v in core_values_records])
        
        await websocket.send_json({"type": "log", "message": "👔 Yönetici Ajan uyandırıldı, görevler analiz ediliyor..."})
        
        import asyncio
        # Senkron agent çağrısını ayrı thread'de çalıştır (event loop'u bloklamaz)
        final_state = await asyncio.to_thread(
            agent_system.run_multi_agent,
            tasks_text=tasks,
            core_values=core_values_text,
            energy_level=energy_level
        )
        
        # Logları gönder
        for log in final_state.get("logs", []):
            await websocket.send_json({"type": "log", "message": log})
        
        # Motivasyon mesajını gönder
        if final_state.get("motivation_message"):
            await websocket.send_json({"type": "motivation", "message": final_state["motivation_message"]})
        
        # Analiz gönder
        if final_state.get("analysis"):
            await websocket.send_json({"type": "analysis", "message": final_state["analysis"]})
        
        # Programı gönder
        if final_state.get("schedule"):
            await websocket.send_json({"type": "schedule", "data": final_state["schedule"]})
        
        # Takvim durumu
        if final_state.get("calendar_status"):
            await websocket.send_json({"type": "log", "message": f"📅 {final_state['calendar_status']}"})
        
        # Veritabanına kaydet
        plan_record = PlanHistory(
            plan_data=json.dumps({
                "tasks": tasks,
                "energy_level": energy_level,
                "analysis": final_state.get("analysis"),
                "schedule": final_state.get("schedule"),
                "calendar_status": final_state.get("calendar_status"),
                "motivation_message": final_state.get("motivation_message")
            }, ensure_ascii=False)
        )
        db.add(plan_record)
        db.commit()
        
        await websocket.send_json({"type": "done"})
        await websocket.close()
        
    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        print(f"WebSocket hatası: {e}")
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
            await websocket.close()
        except Exception:
            pass

class CoreValueCreate(BaseModel):
    name: str
    description: str

@app.get("/api/v1/core-values", dependencies=[Depends(verify_api_key)])
def get_core_values(db: Session = Depends(get_db)):
    return db.query(CoreValue).all()

@app.post("/api/v1/core-values", dependencies=[Depends(verify_api_key)])
def create_core_value(value: CoreValueCreate, db: Session = Depends(get_db)):
    db_value = CoreValue(name=value.name, description=value.description)
    db.add(db_value)
    db.commit()
    db.refresh(db_value)
    return db_value

@app.delete("/api/v1/core-values/{value_id}", dependencies=[Depends(verify_api_key)])
def delete_core_value(value_id: int, db: Session = Depends(get_db)):
    db_value = db.query(CoreValue).filter(CoreValue.id == value_id).first()
    if not db_value:
        raise HTTPException(status_code=404, detail="Value not found")
    db.delete(db_value)
    db.commit()
    return {"message": "Deleted successfully"}

# Frontend Mount - This must be at the end so it doesn't shadow API routes
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
