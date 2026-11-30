
from app.database.connection import engine
from app.database.base import Base

# Import models so SQLAlchemy registers their tables
from app.database.models import Workflow, AgentExecution, Report


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("NEXUS AI database tables created successfully!")


if __name__ == "__main__":
    create_tables()
