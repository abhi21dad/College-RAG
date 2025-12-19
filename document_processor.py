
import os
import logging
import fitz  
from pdf2image import convert_from_path
import pytesseract
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def smart_pdf_loader(path: str, role_metadata: str) -> List[Document]:
    """
    Load a single PDF file and tag it with access role metadata.
    """
    docs = []
    try:
        with fitz.open(path) as pdf:
            for page_num, page in enumerate(pdf):
                text = page.get_text("text")
                if text.strip():
                   
                    metadata = {
                        "page": page_num + 1, 
                        "source": os.path.basename(path),
                        "access_role": role_metadata 
                    }
                    docs.append(Document(page_content=text, metadata=metadata))
        if docs:
            return docs
    except Exception as e:
        logging.warning(f"PyMuPDF failed for {path}: {e}. Falling back to OCR.")

   
    try:
        images = convert_from_path(path)
        for page_num, image in enumerate(images):
            text = pytesseract.image_to_string(image)
            if text.strip():
                
                metadata = {
                    "page": page_num + 1, 
                    "source": os.path.basename(path),
                    "access_role": role_metadata
                }
                docs.append(Document(page_content=text, metadata=metadata))
    except Exception as e:
        logging.error(f"OCR failed for {path}: {e}")
    return docs

def load_documents(folder_path: str, role_metadata: str) -> List[Document]:
    """
    Load all PDFs from a specific folder, assigning a role to them.
    """
    all_docs = []
    for filename in os.listdir(folder_path):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(folder_path, filename)
            docs = smart_pdf_loader(pdf_path, role_metadata)
            all_docs.extend(docs)
    return all_docs

def split_documents_into_chunks(documents: List[Document], chunk_size: int, chunk_overlap: int) -> List[Document]:
    """
    Splits documents into chunks. The metadata is automatically carried over.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    split_docs = text_splitter.split_documents(documents)
    logging.info(f"Total chunks after splitting: {len(split_docs)}")
    return split_docs

