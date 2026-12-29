import os
from pathlib import Path

from settings import PROJECT_ROOT

from utils.tos import TosClient

TOS_PATH_PREFIX = "navigator/pdf"


# upload a file from local to tos and get presigned url
def upload_file_to_tos(file_path: str) -> str:
    tos_client = TosClient()

    file_name = os.path.basename(file_path)

    remote_file_path = os.path.join(TOS_PATH_PREFIX, file_name)

    tos_client.PutFileToTos(
        remote_file_path,
        file_path,
    )

    temp_url = tos_client.PresignUrl(
        remote_file_path,
    )

    # Extract the share url.
    presign_ulr = temp_url.split("\n")[2][len("Share: "):]

    return presign_ulr


# ===================== 替换后的pdf_presign函数 - 纯本地读取，无任何云端逻辑 =====================
def pdf_presign(file_path):
    """Resolve a PDF filename under the configurable local PDF directory."""
    local_pdf_dir = Path(os.getenv("PDF_DIR", str(PROJECT_ROOT / "data"))).expanduser()
    local_pdf_full_path = local_pdf_dir / os.path.basename(file_path)
    if not local_pdf_full_path.exists():
        raise FileNotFoundError(f"Local PDF not found: {local_pdf_full_path}")
    return str(local_pdf_full_path)
