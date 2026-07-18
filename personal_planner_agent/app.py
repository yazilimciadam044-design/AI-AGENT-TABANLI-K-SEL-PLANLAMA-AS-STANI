import streamlit as st
import requests

st.set_page_config(page_title="Chrono-Cognitive Engine", layout="wide", initial_sidebar_state="expanded")

# --- Premium UI CSS ---
st.markdown("""
<style>
    .main { background-color: #0E1117; }
    h1, h2, h3 { color: #00E5FF; font-family: 'Inter', sans-serif; }
    .stSlider > div > div > div > div { background-color: #00E5FF; }
    .task-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(0, 229, 255, 0.3);
        border-radius: 12px; padding: 15px; margin-bottom: 10px; transition: 0.3s;
    }
    .task-card:hover { background: rgba(0, 229, 255, 0.1); border: 1px solid rgba(0, 229, 255, 0.6); transform: translateY(-2px); }
    .time-badge { background-color: #FF007F; color: white; padding: 5px 10px; border-radius: 8px; font-weight: bold; font-size: 14px; }
    .value-badge { background-color: #7B2CBF; color: white; padding: 3px 8px; border-radius: 4px; font-size: 12px; float: right; }
    .cog-load { color: #FFD700; font-size: 13px; margin-top: 8px; display: block; }
    .agent-log { background-color: #1E1E1E; color: #4AF626; padding: 10px; font-family: monospace; border-left: 3px solid #4AF626; margin-bottom: 5px; }
</style>
""", unsafe_allow_html=True)

st.title("🧠 Multi-Agent Chrono-Cognitive Engine")
st.markdown("*Yönetici, Planlayıcı ve Takvim ajanlarının senkronize çalıştığı LangGraph mimarisi.*")

col1, col2 = st.columns([1, 2])

with col1:
    st.markdown("### 🔋 Anlık Durumunuz")
    energy_level = st.slider("Enerji Seviyeniz (1 = Çok Yorgun, 10 = Zıpkın Gibi)", min_value=1, max_value=10, value=5)
    
    st.markdown("### 📝 Görevleriniz")
    user_tasks = st.text_area(
        "Aklınızdakileri dökün (Sırası önemli değil):",
        height=200,
        placeholder="Örn: 2 saat rapor yazmam lazım. Spora gitmeliyim. Bunları takvime de ekle."
    )
    
    submit_btn = st.button("🔮 Ajan Ekibini Çalıştır", type="primary", use_container_width=True)

with col2:
    if submit_btn:
        if not user_tasks.strip():
            st.warning("Lütfen planlanacak görevleri girin.")
        else:
            with st.spinner("Ajanlar kendi aralarında anlaşıyor (LangGraph çalışıyor)..."):
                try:
                    from agent import MultiAgentSystem
                    from database import get_db, init_db, CoreValue, PlanHistory
                    import json
                    
                    init_db()
                    agent_system = MultiAgentSystem()
                    
                    db = next(get_db())
                    core_values_records = db.query(CoreValue).all()
                    core_values_text = ", ".join([f"{v.name} ({v.description})" for v in core_values_records])
                    
                    final_state = agent_system.run_multi_agent(
                        tasks_text=user_tasks,
                        core_values=core_values_text,
                        energy_level=energy_level
                    )
                    
                    plan_record = PlanHistory(
                        plan_data=json.dumps({
                            "tasks": user_tasks,
                            "energy_level": energy_level,
                            "analysis": final_state.get("analysis"),
                            "schedule": final_state.get("schedule"),
                            "calendar_status": final_state.get("calendar_status"),
                            "motivation_message": final_state.get("motivation_message")
                        }, ensure_ascii=False)
                    )
                    db.add(plan_record)
                    db.commit()
                    
                    result = {
                        "motivation_message": final_state.get("motivation_message"),
                        "analysis": final_state.get("analysis"),
                        "schedule": final_state.get("schedule"),
                        "calendar_status": final_state.get("calendar_status"),
                        "logs": final_state.get("logs")
                    }
                    
                    st.success("✅ Multi-Agent Ekibi İşlemi Tamamladı!")
                    
                    # Ajan Logları
                    st.markdown("### 📡 Ajan İletişim Kayıtları (Agent Logs)")
                    for log in result.get("logs", []):
                        st.markdown(f'<div class="agent-log">{log}</div>', unsafe_allow_html=True)
                        
                    # Motivasyon Mesajı
                    if result.get("motivation_message"):
                        st.success(f"💪 **Motivasyon:** {result.get('motivation_message')}")
                        
                    # AI Analizi
                    with st.expander("🤖 Planlayıcı Ajanın Analiz Raporu", expanded=True):
                        st.write(result.get("analysis", "Analiz bulunamadı."))
                        
                    # Takvim Onayı
                    if result.get("calendar_status"):
                        st.info(result.get("calendar_status"))
                        
                    # Görev Kartları
                    st.markdown("### 📅 Kesinleşen Günlük Takviminiz")
                    schedule = result.get("schedule", [])
                    if schedule:
                        for item in schedule:
                            st.markdown(f"""
                            <div class="task-card">
                                <div><span class="time-badge">{item.get('time')}</span><span class="value-badge">💎 {item.get('alignment')}</span></div>
                                <div style="margin-top: 10px; font-size: 16px;">{item.get('task')}</div>
                                <span class="cog-load">⚡ Bilişsel Yük: {item.get('cognitive_load')}/10</span>
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.write("Görev bulunamadı.")
                        
                except Exception as e:
                    st.error(f"İşlem sırasında bir hata oluştu: {e}")
