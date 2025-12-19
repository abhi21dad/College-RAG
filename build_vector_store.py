
import os
import logging
from dotenv import load_dotenv
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings

import config
from document_processor import load_documents, split_documents_into_chunks

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def build_and_persist_vector_store():
    load_dotenv()
    logging.info("--- Starting Vector Store Build Process with Access Roles ---")

    all_documents = []
   
    if not os.path.exists(config.PDF_DATA_PATH):
        logging.error(f"Data directory not found at: {config.PDF_DATA_PATH}")
        return

    for role in os.listdir(config.PDF_DATA_PATH):
        role_path = os.path.join(config.PDF_DATA_PATH, role)
        if os.path.isdir(role_path):
            logging.info(f"Loading documents for role: '{role}' from {role_path}")
            
            documents = load_documents(role_path, role_metadata=role)
            all_documents.extend(documents)

    if not all_documents:
        logging.warning("No documents found to process. Aborting.")
        return
    
    logging.info(f"Total documents loaded across all roles: {len(all_documents)}")

    chunks = split_documents_into_chunks(all_documents, config.CHUNK_SIZE, config.CHUNK_OVERLAP)

    embeddings = OpenAIEmbeddings(model=config.EMBEDDING_MODEL_NAME)
    
    logging.info(f"Building Chroma vector store at: {config.PERSIST_DIRECTORY}")
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=config.PERSIST_DIRECTORY
    )
    
    logging.info("--- Secure Chroma Vector Store built successfully! ---")

if __name__ == "__main__":
    build_and_persist_vector_store()

