"""
Literature search via Europe PMC (free, no API key).
"""
import httpx
import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

EUROPEPMC_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

class SearchRequest(BaseModel):
    query: str
    limit: int = 3

@router.post("/search-literature")
async def search_literature(req: SearchRequest):
    """Search Europe PMC for papers matching the query."""
    params = {
        "query": req.query,
        "format": "json",
        "resultType": "core",  # includes abstract
        "pageSize": req.limit,
    }
    
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(EUROPEPMC_URL, params=params)
            r.raise_for_status()
            data = r.json()
            
            results = []
            for hit in data.get("resultList", {}).get("result", []):
                results.append({
                    "title": hit.get("title", "No title"),
                    "authors": hit.get("authorString", ""),
                    "journal": hit.get("journalTitle", ""),
                    "year": hit.get("pubYear", ""),
                    "abstract": hit.get("abstractText", "No abstract available."),
                    "pmid": hit.get("pmid", ""),
                    "doi": hit.get("doi", ""),
                })
            
            return {"results": results, "count": len(results)}
    
    except Exception as e:
        raise HTTPException(500, f"Literature search failed: {e}")
