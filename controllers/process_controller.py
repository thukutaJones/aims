import tempfile, os
from fastapi import UploadFile, HTTPException
from services.statement_service import process_statement_pdf

async def process_uploaded_statement(file: UploadFile):
    # Save file temporarily
    try:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        tmp.write(await file.read())
        tmp.close()

        results = await process_statement_pdf(tmp.name)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {e}")
    finally:
        if os.path.exists(tmp.name):
            os.remove(tmp.name)
