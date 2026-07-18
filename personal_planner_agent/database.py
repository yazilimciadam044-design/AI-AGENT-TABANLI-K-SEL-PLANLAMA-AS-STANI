from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./planner.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class CoreValue(Base):
    __tablename__ = "core_values"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(String)

class EnergyLog(Base):
    __tablename__ = "energy_logs"
    id = Column(Integer, primary_key=True, index=True)
    energy_level = Column(Integer) # 1 to 10
    timestamp = Column(DateTime, default=datetime.utcnow)

class TaskLog(Base):
    __tablename__ = "task_logs"
    id = Column(Integer, primary_key=True, index=True)
    task_name = Column(String)
    cognitive_load = Column(Integer) # 1 to 10
    completed = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

class PlanHistory(Base):
    __tablename__ = "plan_history"
    id = Column(Integer, primary_key=True, index=True)
    plan_data = Column(String) # JSON format string
    timestamp = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)
    
    # Varsayılan temel değerleri ekleyelim (Eğer veritabanı boşsa)
    db = SessionLocal()
    if not db.query(CoreValue).first():
        default_values = [
            CoreValue(name="Sağlık", description="Fiziksel ve zihinsel sağlık her şeyden önemlidir."),
            CoreValue(name="Kariyer", description="Mesleki gelişim ve finansal özgürlük."),
            CoreValue(name="Aile/Sosyal", description="Sevdiklerine vakit ayırmak ve güçlü bağlar kurmak.")
        ]
        db.add_all(default_values)
        db.commit()
    db.close()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
    print("Veritabanı başlatıldı.")
