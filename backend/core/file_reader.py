"""
Universal file reader — CSV, TSV, TXT, XLSX, XLS.
Auto-detects delimiter for text formats.
"""
import io
import pandas as pd


def read_any(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """
    Read any tabular file and return a DataFrame.
    Supports: .csv, .tsv, .txt, .xlsx, .xls
    """
    name = (filename or "").lower()

    # Excel
    if name.endswith((".xlsx", ".xls", ".xlsm")):
        try:
            return pd.read_excel(io.BytesIO(file_bytes))
        except Exception as e:
            raise ValueError(f"Could not read Excel file: {e}")

    # Text formats
    if name.endswith((".csv", ".tsv", ".txt", "")) or "." not in name:
        # try delimiters in order of likelihood
        for sep in [",", "\t", ";", "|"]:
            try:
                df = pd.read_csv(io.BytesIO(file_bytes), sep=sep)
                # heuristic: if we got >1 column, this was right
                if df.shape[1] > 1:
                    return df
            except Exception:
                continue
        # fallback: read as csv with default
        return pd.read_csv(io.BytesIO(file_bytes))

    raise ValueError(f"Unsupported file type: {filename}")
