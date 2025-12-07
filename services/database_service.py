from sqlalchemy import Column, Integer, String, Text, DateTime, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config.settings import Config
import traceback

Base = declarative_base()

class Analysis(Base):
    __tablename__ = 'analyses'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    function_name = Column(String(255), nullable=False)
    error_message = Column(Text, nullable=True)
    error_code = Column(String(100), nullable=True)
    code_snippet = Column(Text, nullable=True)
    ai_analysis = Column(Text, nullable=False)
    issue_type = Column(String(50), default='error')
    fix_category = Column(String(50), nullable=True)  # OPERATIONAL or CODE
    priority = Column(String(20), nullable=True)  # HIGH, MEDIUM, LOW
    status = Column(String(50), default='analyzed')
    created_at = Column(DateTime, default=datetime.utcnow)
    jira_ticket = Column(String(100), nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'function_name': self.function_name,
            'error_log': self.error_message,
            'error_code': self.error_code,
            'code_snippet': self.code_snippet,
            'ai_analysis': self.ai_analysis,
            'issue_type': self.issue_type,
            'fix_category': self.fix_category,
            'priority': self.priority,
            'status': self.status,
            'jira_ticket': self.jira_ticket,
            'timestamp': self.created_at.isoformat() if self.created_at else None
        }

# Database setup
try:
    engine = create_engine(Config.DATABASE_URL, echo=False, pool_pre_ping=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    print("✅ Database connection established")
except Exception as e:
    print(f"❌ Database connection failed: {e}")
    engine = None
    SessionLocal = None

def init_db():
    """Initialize database tables"""
    try:
        if engine:
            Base.metadata.create_all(bind=engine)
            print("✅ Database tables created successfully")
        else:
            print("⚠️  Database engine not initialized")
    except Exception as e:
        print(f"❌ Failed to create tables: {e}")
        traceback.print_exc()

def get_db():
    """Get database session"""
    if SessionLocal is None:
        return None
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        print(f"❌ Database session error: {e}")
        return None

def save_analysis(function_name, error_message, error_code, code_snippet, ai_analysis, issue_type='error', fix_category=None, priority=None, jira_ticket=None):
    """Save analysis to database"""
    try:
        db = get_db()
        if db is None:
            print("⚠️  Database not available, skipping save")
            return None
            
        analysis = Analysis(
            function_name=function_name,
            error_message=error_message,
            error_code=error_code,
            code_snippet=code_snippet,
            ai_analysis=ai_analysis,
            issue_type=issue_type,
            fix_category=fix_category,
            priority=priority,
            jira_ticket=jira_ticket,
            status='analyzed'
        )
        
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        
        result = analysis.to_dict()
        db.close()
        
        print(f"✅ Analysis saved to database with ID: {analysis.id}")
        return result
        
    except Exception as e:
        print(f"❌ Failed to save analysis: {e}")
        traceback.print_exc()
        if db:
            db.rollback()
            db.close()
        return None

def get_all_analyses(limit=50):
    """Get all analyses from database"""
    try:
        db = get_db()
        if db is None:
            print("⚠️  Database not available")
            return []
            
        analyses = db.query(Analysis).order_by(Analysis.created_at.desc()).limit(limit).all()
        result = [analysis.to_dict() for analysis in analyses]
        db.close()
        
        print(f"✅ Retrieved {len(result)} analyses from database")
        return result
        
    except Exception as e:
        print(f"❌ Failed to retrieve analyses: {e}")
        traceback.print_exc()
        if db:
            db.close()
        return []

def get_analysis_by_id(analysis_id):
    """Get specific analysis by ID"""
    try:
        db = get_db()
        if db is None:
            return None
            
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        result = analysis.to_dict() if analysis else None
        db.close()
        
        return result
        
    except Exception as e:
        print(f"❌ Failed to retrieve analysis: {e}")
        if db:
            db.close()
        return None