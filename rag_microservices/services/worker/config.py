import os
from dotenv import load_dotenv

load_dotenv()

# --- Database Config ---
DB_NAME = os.getenv("POSTGRES_DB")
DB_USER = os.getenv("POSTGRES_USER")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")
DB_HOST = "postgres"
DB_PORT = "5432"

# --- LightRAG Config ---
LIGHTRAG_STORAGE_TYPE = os.getenv("LIGHTRAG_STORAGE_TYPE", "postgres_neo4j")
LIGHTRAG_PG_CONNECTION_STRING = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
LIGHTRAG_NEO4J_URI = os.getenv("LIGHTRAG_NEO4J_URI")
LIGHTRAG_NEO4J_USERNAME = os.getenv("LIGHTRAG_NEO4J_USERNAME")
LIGHTRAG_NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "neo4jpassword")

# ============================================
# LLM CONFIGURATION (Centralized)
# ============================================

# Temperature Settings (0.0 = deterministic, 1.0 = creative)
# Used in: worker/llm/groq.py, query_api/llm_router.py, common/query_decomposition.py
LLM_TEMPERATURE_ENTITY = float(os.getenv("LLM_TEMPERATURE_ENTITY", "0.1"))        # Entity extraction
LLM_TEMPERATURE_DECOMP = float(os.getenv("LLM_TEMPERATURE_DECOMP", "0.3"))        # Query decomposition
LLM_TEMPERATURE_SYNTHESIS = float(os.getenv("LLM_TEMPERATURE_SYNTHESIS", "0.7"))  # Response synthesis

# Token Limits (max output tokens per LLM call)
# Used in: query_api/llm_router.py, common/query_decomposition.py
LLM_MAX_TOKENS_DECOMP = int(os.getenv("LLM_MAX_TOKENS_DECOMP", "200"))           # Decomposition output
LLM_MAX_TOKENS_SYNTHESIS = int(os.getenv("LLM_MAX_TOKENS_SYNTHESIS", "500"))     # Final answer
LLM_MAX_TOKENS_FULL = int(os.getenv("LLM_MAX_TOKENS_FULL", "1500"))              # Full context responses

# ============================================
# WORKER CONFIGURATION
# ============================================

# Retry and Backoff (exponential backoff for failed documents)
# Used in: worker/processors/rag_processor.py, worker/main.py
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))                                  # Max retries before rejection
WORKER_BACKOFF_BASE = int(os.getenv("WORKER_BACKOFF_BASE", "30"))                # Initial backoff (seconds)
WORKER_BACKOFF_DELAYS = [int(x.strip()) for x in os.getenv("WORKER_BACKOFF_DELAYS", "30,60,120,300").split(",")]  # Progressive delays
WORKER_DOC_DELAY = int(os.getenv("WORKER_DOC_DELAY", "2"))                       # Delay between documents (seconds)

# ============================================
# DATABASE CONFIGURATION (Vector Indexes)
# ============================================

# HNSW Index Parameters (pgvector performance tuning)
# Used in: db_init SQL files, migration scripts
# Higher m = better recall but more memory (recommended: 16-32)
# Higher ef_construction = slower build but better index quality (recommended: 64-128)
HNSW_M = int(os.getenv("HNSW_M", "16"))                                           # Max connections per node
HNSW_EF_CONSTRUCTION = int(os.getenv("HNSW_EF_CONSTRUCTION", "64"))              # Construction quality

# ============================================
# API/QUERY CONFIGURATION
# ============================================

# RAG Query Defaults
# Used in: query_api/schemas, query_api/routers
RAG_CHUNK_TOP_K = int(os.getenv("RAG_CHUNK_TOP_K", "15"))                        # Number of chunks to retrieve
API_DEFAULT_PER_PAGE = int(os.getenv("API_DEFAULT_PER_PAGE", "20"))              # Default pagination size

# ============================================
# EMBEDDING CONFIGURATION (Gemini-specific)
# ============================================

# Gemini Embedding Task Type
# Used in: worker/llm/embeddings.py
# Possible values: retrieval_document, retrieval_query, semantic_similarity, classification, clustering
GEMINI_TASK_TYPE = os.getenv("GEMINI_TASK_TYPE", "retrieval_document")
WORKSPACE = os.getenv("WORKSPACE", "default")

# --- RAG-Anything Config ---
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 512))
CHUNK_OVERLAP_SIZE = int(os.getenv("CHUNK_OVERLAP_SIZE", 128))
CONTEXT_WINDOW = int(os.getenv("CONTEXT_WINDOW", 4096))
LLM_MODEL = os.getenv("WORKER_LLM_MODEL", "gpt-4o-mini")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", 768))
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "gemini").strip().lower()  # "gemini" or "openai"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/text-embedding-004")  # Gemini model
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").strip().lower()
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "llama3.1:8b-instruct")
LOCAL_LLM_BASE_URL = os.getenv("LOCAL_LLM_BASE_URL", "http://host.docker.internal:11434").rstrip("/")
LOCAL_LLM_TIMEOUT = int(os.getenv("LOCAL_LLM_TIMEOUT", "60"))
LOCAL_LLM_TEMPERATURE = float(os.getenv("LOCAL_LLM_TEMPERATURE", "0.15"))
ENABLE_MULTIMODAL_IMAGES = os.getenv("ENABLE_MULTIMODAL_IMAGES", "false").lower() == "true"
ENABLE_IMAGE_PROCESSING = os.getenv("ENABLE_IMAGE_PROCESSING", "false").lower() == "true"
ENABLE_TABLE_PROCESSING = os.getenv("ENABLE_TABLE_PROCESSING", "true").lower() == "true"
ENABLE_EQUATION_PROCESSING = os.getenv("ENABLE_EQUATION_PROCESSING", "true").lower() == "true"
INCLUDE_CAPTIONS = os.getenv("INCLUDE_CAPTIONS", "false").lower() == "true"
CONTEXT_FILTER_CONTENT_TYPES = [part.strip() for part in os.getenv("CONTEXT_FILTER_CONTENT_TYPES", "text").split(",") if part.strip()]
WORKING_DIR = os.getenv("WORKING_DIR", "/app/data/rag_storage")
DATA_ROOT = os.getenv("DATA_ROOT", "/app/data")
DOCUMENTS_ROOT = os.path.join(DATA_ROOT, "documents")
ENABLE_TABLE_SIMPLIFICATION = os.getenv("ENABLE_TABLE_SIMPLIFICATION", "true").lower() == "true"
TABLE_MAX_ROWS = int(os.getenv("TABLE_MAX_ROWS", "40"))
TABLE_MAX_COLS = int(os.getenv("TABLE_MAX_COLS", "20"))
TABLE_MAX_CHARS = int(os.getenv("TABLE_MAX_CHARS", "4000"))
MULTIMODAL_MODEL_PREFIXES = ("gpt-4o", "gpt-4.1", "gpt-4-turbo", "o4")
PARSER = os.getenv("PARSER", "docling")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def build_lightrag_kwargs() -> dict:
    """
    Construye la configuración adicional para LightRAG
    según el tipo de almacenamiento solicitado.
    """
    kwargs = {
        "chunk_token_size": CHUNK_SIZE,
        "chunk_overlap_token_size": CHUNK_OVERLAP_SIZE,
        "addon_params": {"timeout": 600},  # Reduced from 1200s to 600s for faster failure detection
    }
    
    # Add rerank model function if Cohere API key is available
    if COHERE_API_KEY:
        # Import locally to avoid circular dependencies
        # Each service (worker/query_api) should define its own cohere_rerank_func
        try:
            from services.worker.processors.rag_processor import cohere_rerank_func
            kwargs["rerank_model_func"] = cohere_rerank_func
        except ImportError:
            # If import fails (e.g., in query_api), it should have its own definition
            pass


    storage_type = (LIGHTRAG_STORAGE_TYPE or "postgres_neo4j").lower()

    if "postgres" in storage_type:
        kwargs.update(
            {
                "kv_storage": "PGKVStorage",
                "vector_storage": "PGVectorStorage",
                "doc_status_storage": "PGDocStatusStorage",
            }
        )
        os.environ.setdefault("POSTGRES_HOST", DB_HOST)
        os.environ.setdefault("POSTGRES_PORT", DB_PORT)
        if DB_USER:
            os.environ.setdefault("POSTGRES_USER", DB_USER)
        if DB_PASSWORD:
            os.environ.setdefault("POSTGRES_PASSWORD", DB_PASSWORD)
        if DB_NAME:
            os.environ.setdefault("POSTGRES_DATABASE", DB_NAME)

    if "neo4j" in storage_type:
        kwargs["graph_storage"] = "Neo4JStorage"
        if LIGHTRAG_NEO4J_URI:
            os.environ.setdefault("NEO4J_URI", LIGHTRAG_NEO4J_URI)
        if LIGHTRAG_NEO4J_USERNAME:
            os.environ.setdefault("NEO4J_USERNAME", LIGHTRAG_NEO4J_USERNAME)
        if LIGHTRAG_NEO4J_PASSWORD:
            os.environ.setdefault("NEO4J_PASSWORD", LIGHTRAG_NEO4J_PASSWORD)

    os.environ.setdefault("WORKSPACE", WORKSPACE)
    return kwargs
