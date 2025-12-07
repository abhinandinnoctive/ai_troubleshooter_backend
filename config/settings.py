from dotenv import load_dotenv
import os

load_dotenv()

class Config:
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ai_troubleshooter.db")
    PORT = int(os.getenv("PORT", 5055))
    SECRET_KEY = os.getenv("SECRET_KEY", "secret!")
    ENV = os.getenv("ENV", "production")
    PROJECT_NAME = os.getenv("PROJECT_NAME")

    JIRA_DOMAIN = os.getenv("JIRA_DOMAIN")
    JIRA_EMAIL = os.getenv("JIRA_EMAIL")
    JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
    JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY")
    JIRA_ISSUE_TYPE = os.getenv("JIRA_ISSUE_TYPE")
