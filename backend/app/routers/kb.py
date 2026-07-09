from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from typing import List, Dict, Any
from app.services.rag_service import RagService
from app.routers.auth import get_current_user

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base & RAG"])

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user = Depends(get_current_user)
):
    # Check file extension
    import os
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".pdf", ".docx", ".doc", ".txt"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload PDF, DOCX or TXT."
        )
        
    content = await file.read()
    success = RagService.index_document(file.filename, content)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process and index document '{file.filename}'."
        )
        
    return {"message": f"Document '{file.filename}' successfully uploaded and indexed."}

@router.get("/documents", response_model=List[Dict[str, Any]])
def get_documents(
    current_user = Depends(get_current_user)
):
    return RagService.list_documents()

@router.delete("/document/{filename}")
def delete_document(
    filename: str,
    current_user = Depends(get_current_user)
):
    success = RagService.delete_document(filename)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{filename}' not found in knowledge base."
        )
    return {"message": f"Document '{filename}' successfully deleted."}

@router.post("/reindex")
def reindex_knowledge_base(
    current_user = Depends(get_current_user)
):
    success = RagService.reindex_all()
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reindex knowledge base documents."
        )
    return {"message": "Knowledge base successfully reindexed."}
