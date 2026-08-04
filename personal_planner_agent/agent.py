import os
from typing import TypedDict, List, Optional, Annotated
import operator
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END

load_dotenv()

from tenacity import retry, stop_after_attempt, wait_exponential

# --- State Definition ---
class AgentState(TypedDict):
    tasks: str
    energy_level: int
    core_values: str
    
    logs: Annotated[List[str], operator.add] # Logları birleştirerek tutar
    needs_calendar: bool
    
    motivation_message: Optional[str]
    analysis: Optional[str]
    schedule: Optional[list]
    calendar_status: Optional[str]

# --- Structured Output Models ---
class TaskItem(BaseModel):
    time: str = Field(description="Görevin yapılacağı zaman. Format: HH:MM")
    task: str = Field(description="Görevin adı ve açıklaması")
    cognitive_load: int = Field(description="Tahmini bilişsel yük (1-10 arası).")
    alignment: str = Field(description="Hangi 'Temel Değer' (Core Value) ile hizalandığı.")

class SchedulePlan(BaseModel):
    analysis: str = Field(description="Planın analizi.")
    schedule: List[TaskItem] = Field(description="Günlük görev listesi.")

class SupervisorDecision(BaseModel):
    needs_calendar: bool = Field(description="Eğer verilen görevlerin içinde bir tarih/saat gerektiren veya takvime eklenmesi mantıklı olan bir iş varsa True, aksi halde False döner.")
    reasoning: str = Field(description="Neden böyle karar verdiğinin kısa bir açıklaması.")

class MotivationMessage(BaseModel):
    message: str = Field(description="Kullanıcının görevlerine ve enerji seviyesine uygun, kısa ve öz motive edici bir mesaj.")

class MultiAgentSystem:
    def __init__(self):
        self.gemini_llm = None
        self.groq_llm = None
        
        # Gemini LLM başlatma
        if os.getenv("GOOGLE_API_KEY"):
            try:
                self.gemini_llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0.2)
            except Exception as e:
                print(f"[UYARI] Gemini başlatılamadı: {e}")
        
        # Groq LLM başlatma
        if os.getenv("GROQ_API_KEY"):
            try:
                self.groq_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.2)
            except Exception as e:
                print(f"[UYARI] Groq başlatılamadı: {e}")
        
        # Fallback zinciri oluştur
        if self.gemini_llm and self.groq_llm:
            self.llm = self.gemini_llm.with_fallbacks([self.groq_llm])
        elif self.gemini_llm:
            self.llm = self.gemini_llm
        elif self.groq_llm:
            self.llm = self.groq_llm
        else:
            raise ValueError("API Anahtarı bulunamadı veya hiçbir LLM başlatılamadı! .env dosyasını kontrol edin.")
        
        # Ajanların Kurulumu
        self._build_graph()
        
    def _supervisor_node(self, state: AgentState) -> dict:
        prompt = ChatPromptTemplate.from_template(
            "Sen takımın Yöneticisisin (Supervisor). Aşağıdaki görev listesini incele. "
            "Kullanıcı bu görevleri bir takvime kaydetmek, rezerve etmek veya planına işlemek istiyor mu? "
            "Sadece değerlendir.\n\nGörevler: {tasks}"
        )
        chain = prompt | self.llm.with_structured_output(SupervisorDecision)
        
        @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
        def _invoke_supervisor():
            return chain.invoke({"tasks": state["tasks"]})
            
        try:
            decision = _invoke_supervisor()
        except Exception as e:
            decision = SupervisorDecision(needs_calendar=False, reasoning=f"Hata oluştu: {str(e)}")
        
        log_msg = f"👔 Yönetici Ajan: Görevleri inceledim. Takvim kaydı gerekli mi? {'Evet' if decision.needs_calendar else 'Hayır'}. Sebep: {decision.reasoning}"
        
        return {
            "needs_calendar": decision.needs_calendar,
            "logs": [log_msg]
        }
        
    def _planner_node(self, state: AgentState) -> dict:
        prompt = ChatPromptTemplate.from_template(
            "Sen Chrono-Planner ajansın. Görevleri kullanıcının enerji seviyesine (1-10) ve temel değerlerine göre katı bir JSON yapısıyla planla.\n"
            "Veritabanı: {core_values}\n"
            "Enerji: {energy_level}\n"
            "Görevler: {tasks}"
        )
        chain = prompt | self.llm.with_structured_output(SchedulePlan)
        
        @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
        def _invoke_planner():
            return chain.invoke({
                "tasks": state["tasks"],
                "core_values": state["core_values"],
                "energy_level": state["energy_level"]
            })
            
        try:
            plan = _invoke_planner()
        except Exception as e:
            plan = SchedulePlan(analysis=f"Planlama sırasında hata oluştu: {str(e)}", schedule=[])
        
        log_msg = "🧠 Planlayıcı Ajan: Enerji seviyesi ve değerlere göre program optimize edildi ve Strict JSON formatında hazırlandı."
        
        return {
            "analysis": plan.analysis,
            "schedule": [item.model_dump() for item in plan.schedule],
            "logs": [log_msg]
        }
        
    def _motivation_node(self, state: AgentState) -> dict:
        prompt = ChatPromptTemplate.from_template(
            "Sen bir Motivasyon Ajansın. Kullanıcının enerji seviyesi {energy_level} ve odaklanacağı görevler şunlar: {tasks}. "
            "Kullanıcının temel değerleri: {core_values}. "
            "Onu cesaretlendirecek kısa ve etkili bir mesaj yaz."
        )
        chain = prompt | self.llm.with_structured_output(MotivationMessage)
        
        @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
        def _invoke_motivation():
            return chain.invoke({
                "tasks": state["tasks"],
                "energy_level": state["energy_level"],
                "core_values": state["core_values"]
            })
            
        try:
            result = _invoke_motivation()
            message = result.message
        except Exception as e:
            message = f"Motivasyon mesajı oluşturulamadı: {e}"
            
        log_msg = "🔥 Motivasyon Ajanı: Özel motivasyon mesajı hazırlandı."
        
        return {
            "motivation_message": message,
            "logs": [log_msg]
        }

    def _calendar_node(self, state: AgentState) -> dict:
        # Mock Calendar Integration
        schedule_count = len(state.get("schedule", []))
        log_msg = f"📅 Takvim Ajanı: Planlayıcıdan gelen {schedule_count} adet görev, Google Takvim API simülasyonuna gönderildi ve takvime kilitlendi."
        
        return {
            "calendar_status": "Başarıyla takvime eklendi (.ics dosyası oluşturuldu simülasyonu).",
            "logs": [log_msg]
        }
        
    def _should_continue(self, state: AgentState):
        if state.get("needs_calendar"):
            return "calendar_node"
        return END

    def _build_graph(self):
        builder = StateGraph(AgentState)
        
        # Node'ları ekle
        builder.add_node("supervisor_node", self._supervisor_node)
        builder.add_node("planner_node", self._planner_node)
        builder.add_node("motivation_node", self._motivation_node)
        builder.add_node("calendar_node", self._calendar_node)
        
        # Edge'leri (Bağlantıları) ekle
        builder.add_edge(START, "supervisor_node")
        builder.add_edge("supervisor_node", "planner_node")
        builder.add_edge("planner_node", "motivation_node")
        
        # Conditional Edge (Motivasyon nodu sonrasi takvime gidilsin mi?)
        builder.add_conditional_edges("motivation_node", self._should_continue)
        builder.add_edge("calendar_node", END)
        
        self.graph = builder.compile()

    def run_multi_agent(self, tasks_text: str, core_values: str, energy_level: int) -> dict:
        initial_state = {
            "tasks": tasks_text,
            "core_values": core_values,
            "energy_level": energy_level,
            "logs": [],
            "needs_calendar": False,
            "motivation_message": None,
            "analysis": None,
            "schedule": None,
            "calendar_status": None
        }
        
        final_state = self.graph.invoke(initial_state)
        return final_state

    async def run_multi_agent_stream(self, tasks_text: str, core_values: str, energy_level: int):
        initial_state = {
            "tasks": tasks_text,
            "core_values": core_values,
            "energy_level": energy_level,
            "logs": [],
            "needs_calendar": False,
            "motivation_message": None,
            "analysis": None,
            "schedule": None,
            "calendar_status": None
        }
        
        # We can use .astream to yield state updates from each node
        async for event in self.graph.astream(initial_state):
            yield event
