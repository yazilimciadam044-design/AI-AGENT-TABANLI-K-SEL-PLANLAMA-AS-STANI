# Chrono-Cognitive Engine (AI Tabanlı Kişisel Planlama Asistanı)

## Proje Hakkında
Bu proje, kullanıcıların hedeflerine, değerlerine ve zaman kısıtlamalarına uygun olarak kişiselleştirilmiş, çoklu yapay zeka (Multi-Agent) mimarisiyle çalışan bir planlama asistanıdır. LangChain, LangGraph ve Groq modellerini arkasına alarak ileri düzey bilişsel kapasiteye sahip dinamik zaman planlamaları üretir.

## Mimari
* **Frontend:** Streamlit ile geliştirilmiş modern, premium ve karanlık tema (dark mode) odaklı, kullanıcı dostu arayüz (`frontend.py`).
* **Backend:** FastAPI tabanlı, asenkron ve yüksek performanslı REST API (`backend.py`).
* **Veritabanı:** SQLAlchemy destekli SQLite (`planner.db`), hedefleri, çekirdek değerleri ve planlama geçmişini saklar.
* **Yapay Zeka (Agent) Sistemi:** LangChain & LangGraph kullanılarak yapılandırılmış, Groq üzerinden çalışan ve karmaşık analizler yapabilen Multi-Agent yapısı (`agent.py`).

## Kurulum ve Çalıştırma

### Gereksinimler
* Python 3.9+
* API Anahtarları (Groq API Key vb.)

### 1. Ortamı Hazırlama
Proje klasörüne gidin ve `personal_planner_agent` dizini içerisinde gerekli paketleri yükleyin:

```bash
cd personal_planner_agent
pip install -r requirements.txt
```

### 2. Çevresel Değişkenler
`personal_planner_agent` klasörü içindeki `.env` dosyasını kontrol edin ve eksikse API anahtarlarınızı ilgili yerlere ekleyin:
```env
GROQ_API_KEY=sizin_groq_api_anahtariniz
# Varsa diğer anahtarlar
```

### 3. Backend'i Başlatma
FastAPI sunucusunu başlatmak için proje dizini içerisinde aşağıdaki komutu çalıştırın:
```bash
uvicorn backend:app --reload
```
API varsayılan olarak `http://127.0.0.1:8000` adresinde çalışacaktır. API belgelerine `http://127.0.0.1:8000/docs` adresinden ulaşabilirsiniz.

### 4. Frontend'i Başlatma
Yeni bir terminal sekmesi açın ve Streamlit arayüzünü başlatın:
```bash
streamlit run frontend.py
```
Uygulama arayüzü tarayıcınızda açılacaktır (genellikle `http://localhost:8501`).

## Özellikler
* **Çoklu Agent Yaklaşımı (Multi-Agent System):** Görev kırılımları ve planlama için farklı uzmanlıktaki agent'ların işbirliği.
* **Dinamik Planlama:** Verilen zaman bloğuna ve bilişsel yük (cognitive load) gereksinimlerine göre en uygun görevleri ve alt kırılımlarını listeleme.
* **Modern Arayüz:** Özel yazılmış CSS stilizasyonuyla gelişmiş ve şık bir kullanıcı deneyimi.
