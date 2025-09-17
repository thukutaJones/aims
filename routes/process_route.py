from fastapi import APIRouter, UploadFile, File
from controllers.process_controller import process_uploaded_statement
from models.process_schema import ProcessResponse

router = APIRouter(prefix="/api/v1/process", tags=["Process"])

@router.post("/", response_model=ProcessResponse, status_code=200)
async def process_statement(file: UploadFile = File(...)):
    elements = await process_uploaded_statement(file)
    return {
        "detail": "Processing completed successfully",
        "filename": file.filename,
        "elements": elements,
    }
