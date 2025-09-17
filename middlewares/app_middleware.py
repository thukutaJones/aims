
from fastapi.middleware.cors import CORSMiddleware

def add_app_middleware(app_):
   return app_.add_middleware(
        CORSMiddleware,
        allow_origins=["*","http://localhost:5173","http://localhost:3000"], 
        allow_credentials=True,
        allow_methods=["*"], 
        allow_headers=["*"],
    )
