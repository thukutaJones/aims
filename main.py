from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware
from services.exception_handlers import (
    http_exception_handler,
    validation_exception_handler,
    general_exception_handler,
)
from routes import process_route
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(process_route.router)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)



@app.get("/", tags=["Root"])
def read_root():
    return {"message": "Welcome to AIMS Backend system"}

