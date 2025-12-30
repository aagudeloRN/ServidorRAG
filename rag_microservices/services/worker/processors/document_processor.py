import os
from services.worker.config import DOCUMENTS_ROOT, DATA_ROOT

def resolve_document_path(stored_path: str) -> str:
    """
    Normaliza la ruta almacenada en la BD para ubicar el documento dentro del contenedor del worker.
    Acepta rutas relativas (ej. documents/archivo.pdf) y rutas absolutas legacy (/app/documents/...).
    """
    if not stored_path:
        raise ValueError("El documento no tiene digital_object_path registrado.")

    normalized = str(stored_path).strip().replace("\\", "/")

    def unique(values):
        seen = set()
        for value in values:
            if value and value not in seen:
                seen.add(value)
                yield os.path.normpath(value)

    candidates = []
    if os.path.isabs(normalized):
        candidates.append(normalized)
        if normalized.startswith("/app/documents"):
            suffix = normalized[len("/app/documents"):].lstrip("/")
            candidates.append(os.path.join(DOCUMENTS_ROOT, suffix))
    else:
        rel = normalized.lstrip("./")
        candidates.append(os.path.join(DATA_ROOT, rel))
        if rel.startswith("data/"):
            candidates.append(os.path.join(DATA_ROOT, rel.split("data/", 1)[1]))
        if rel.startswith("documents/"):
            suffix = rel.split("documents/", 1)[1]
            candidates.append(os.path.join(DOCUMENTS_ROOT, suffix))
        else:
            candidates.append(os.path.join(DOCUMENTS_ROOT, rel))
    candidates.append(os.path.join(DOCUMENTS_ROOT, os.path.basename(normalized)))

    checked = []
    for candidate in unique(candidates):
        checked.append(candidate)
        if os.path.exists(candidate):
            return candidate

    raise FileNotFoundError(
        f"No se encontró el archivo para '{stored_path}'. Rutas verificadas: {checked}"
    )
