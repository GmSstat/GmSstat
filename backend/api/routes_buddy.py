from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.encoders import jsonable_encoder

from core.data_profile import profile_dataframe
from core.file_reader import read_any
from core.task_intelligence import predict_task_family

router = APIRouter(prefix="/buddy", tags=["GmS Buddy"])

MAX_BUDDY_UPLOAD_BYTES = 25 * 1024 * 1024


@router.post("/inspect")
async def buddy_inspect(file: UploadFile = File(...)):
    """Profile an uploaded dataset in memory; do not persist or train on it."""
    filename = file.filename or "uploaded.csv"
    allowed = (".csv", ".tsv", ".txt", ".xlsx", ".xls", ".xlsm")

    if not filename.lower().endswith(allowed):
        raise HTTPException(
            status_code=400,
            detail="Supported formats: CSV, TSV, TXT, XLSX, XLS and XLSM."
        )

    raw = await file.read(MAX_BUDDY_UPLOAD_BYTES + 1)
    if len(raw) > MAX_BUDDY_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 25 MB GmS Buddy upload limit."
        )
    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        dataframe = read_any(raw, filename)
        if dataframe.empty:
            raise ValueError("The uploaded sheet contains no data rows.")

        profile = profile_dataframe(dataframe)
        intelligence = predict_task_family(dataframe)

        return jsonable_encoder({
            "filename": filename,
            "profile": profile,
            "task_intelligence": intelligence,
            "privacy": {
                "stored": False,
                "used_for_training": False,
                "message": (
                    "This request profiles the uploaded data in memory. "
                    "The upload is not saved or added to model training."
                )
            }
        })
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Could not inspect this dataset: " + str(exc)
        ) from exc
