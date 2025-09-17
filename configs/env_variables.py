import os
from dotenv import load_dotenv
load_dotenv()


SECRET_KEY = os.getenv('SECRET_KEY')
ALGORITHM = os.getenv('ALGORITHM')
MONGO_DB = os.getenv('MONGO_DB')
DB_NAME=os.getenv('DB_NAME')  
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
