from fastapi import FastAPI,HTTPException
from middlewares.app_middleware import add_app_middleware

class App:
    def __init__(self,title,version,description):
        self.app = FastAPI(title=title, version=version, description=description)

        self.configure_app()
    
    def configure_app(self):
        try:
            add_app_middleware(self.app)
        except HTTPException as e:
            raise e
        except Exception as e :
            raise HTTPException(status_code=400, detail=str(e))

        
    def start(self):
        print('FastAPI started....')
        return self.app
