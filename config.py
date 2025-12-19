
import os


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


PDF_DATA_PATH = os.path.join(BASE_DIR, "data")

PERSIST_DIRECTORY = os.path.join(BASE_DIR, "vector_store", "chroma_store")



CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150



EMBEDDING_MODEL_NAME = "text-embedding-3-small"



LLM_MODEL_NAME = "gpt-4o-mini"
LLM_TEMPERATURE = 0.2



RETRIEVER_K = 5

