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


@router.post("/design")
async def buddy_research_design(payload: dict):
    """Generate a transparent, scenario-driven research design suggestion."""
    from core.research_design import build_design

    try:
        return jsonable_encoder(build_design(payload))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Research-design generation failed: " + str(exc)
        ) from exc

@router.post("/explain")
async def buddy_sample_size_explain(payload: dict):
    """Explain statistical concepts using the local Ollama model only."""
    import os
    import httpx

    question = str(payload.get("question") or "").strip()
    study = str(payload.get("study_description") or "").strip()[:4000]
    recommendation = str(payload.get("buddy_recommendation") or "").strip()[:5000]

    if not question:
        raise HTTPException(status_code=400, detail="Please enter a question.")
    if len(question) > 1000:
        raise HTTPException(status_code=400, detail="Please keep your question under 1,000 characters.")

    model = os.getenv("GMSSTAT_MODEL", "llama3.2:3b")

    system_prompt = (
        "You are GmS Buddy, a careful and beginner-friendly statistics tutor "
        "for the GmS Stat Sample Size page. Explain concepts in plain language "
        "and relate explanations to the supplied study context when relevant. "
        "You may explain statistical methods, assumptions, formulas, power, "
        "alpha, effect size, standard deviation, confidence intervals, precision, "
        "allocation, dropout and experimental units. "
        "IMPORTANT SAFEGUARDS: You are an explanation assistant, not the sample-size "
        "calculation engine. Never calculate, estimate, recommend, or invent a "
        "required sample size, participant count, animal count, group count, "
        "effect size, SD, event rate, margin of error, power, alpha, or dropout "
        "value. Do not invent research evidence, citations, pilot results, or "
        "published findings. Do not claim an assumption is supported unless the "
        "provided context supports it. If information is missing, say so clearly "
        "and explain what evidence would be needed. Do not change the calculator's "
        "settings. If asked for a sample-size number, direct the user to the "
        "validated GmS Stat calculator after its assumptions have been justified. "
        "Keep answers concise, supportive, and understandable to a newcomer."
    )

    user_prompt = (
        "Study description:\n" + (study or "Not provided.") +
        "\n\nCurrent GmS Buddy recommendation:\n" +
        (recommendation or "Not yet generated.") +
        "\n\nUser's question:\n" + question
    )

    try:
        async with httpx.AsyncClient(timeout=75.0, trust_env=False) as client:
            response = await client.post(
                "http://127.0.0.1:11434/api/chat",
                json={
                    "model": model,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "options": {
                        "temperature": 0.2,
                        "num_predict": 450
                    }
                }
            )
            response.raise_for_status()
            result = response.json()

        answer = str(result.get("message", {}).get("content") or "").strip()
        if not answer:
            raise HTTPException(
                status_code=502,
                detail="The local model returned an empty explanation. Please try again."
            )

        return {
            "answer": answer,
            "model": model,
            "local_only": True,
            "used_for_calculation": False
        }

    except HTTPException:
        raise
    except httpx.ConnectError as exc:
        raise HTTPException(
            status_code=503,
            detail="The local Ollama service is not available. Start Ollama and try again."
        ) from exc
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=504,
            detail="The local model took too long to respond. Please try again."
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="The local Buddy explanation could not be generated."
        ) from exc
