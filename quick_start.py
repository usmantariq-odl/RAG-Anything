#!/usr/bin/env python
"""
Quick Start Guide for RAG-Anything

This script shows the simplest way to:
1. Put your files in a folder
2. Process them with RAG
3. Ask questions about them
"""

import os
import asyncio
from pathlib import Path
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc
from raganything import RAGAnything, RAGAnythingConfig

# ======================================
# STEP 1: SET YOUR API KEY
# ======================================
# Option 1: Set it here directly (not recommended for security)
OPENAI_API_KEY = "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"

# Option 2: Set it as environment variable (recommended)
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# For local LLM (LM Studio, Ollama, etc.), also set:
# BASE_URL = "http://localhost:1234/v1"  # Your local LLM URL

BASE_URL = None  # Set to None to use OpenAI's API


# ======================================
# STEP 2: SPECIFY YOUR DOCUMENT FOLDER
# ======================================
# Put all your documents (PDFs, Word, images, etc.) in this folder:
DOCUMENT_FOLDER = "./my_documents"  # Change this to your folder path

# Where to store the RAG database:
RAG_STORAGE = "./rag_storage"

# Where to save processed outputs:
OUTPUT_FOLDER = "./output"


async def main():
    print("=" * 60)
    print("RAG-ANYTHING - QUICK START")
    print("=" * 60)
    
    # Create folders if they don't exist
    os.makedirs(DOCUMENT_FOLDER, exist_ok=True)
    os.makedirs(RAG_STORAGE, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    
    # Configure RAG
    config = RAGAnythingConfig(
        working_dir=RAG_STORAGE,
        parser="mineru",  # Document parser (mineru or docling)
        parse_method="auto",  # Parsing method (auto, ocr, or txt)
        enable_image_processing=True,  # Process images
        enable_table_processing=True,  # Process tables
        enable_equation_processing=True,  # Process equations
    )
    
    # Define LLM function
    def llm_model_func(prompt, system_prompt=None, history_messages=[], **kwargs):
        return openai_complete_if_cache(
            "gpt-4o-mini",  # Model to use
            prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            api_key=OPENAI_API_KEY,
            base_url=BASE_URL,
            **kwargs,
        )
    
    # Define vision model function (for images)
    def vision_model_func(prompt, system_prompt=None, image_data=None, messages=None, **kwargs):
        if messages:
            return openai_complete_if_cache(
                "gpt-4o",
                "",
                messages=messages,
                api_key=OPENAI_API_KEY,
                base_url=BASE_URL,
                **kwargs,
            )
        elif image_data:
            return openai_complete_if_cache(
                "gpt-4o",
                "",
                messages=[
                    {"role": "system", "content": system_prompt} if system_prompt else None,
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}
                            },
                        ],
                    },
                ],
                api_key=OPENAI_API_KEY,
                base_url=BASE_URL,
                **kwargs,
            )
        else:
            return llm_model_func(prompt, system_prompt, **kwargs)
    
    # Define embedding function
    embedding_func = EmbeddingFunc(
        embedding_dim=3072,
        max_token_size=8192,
        func=lambda texts: openai_embed(
            texts,
            model="text-embedding-3-large",
            api_key=OPENAI_API_KEY,
            base_url=BASE_URL,
        ),
    )
    
    # Initialize RAG
    print("\nInitializing RAG-Anything...")
    rag = RAGAnything(
        config=config,
        llm_model_func=llm_model_func,
        vision_model_func=vision_model_func,
        embedding_func=embedding_func,
    )
    
    # ======================================
    # STEP 3: PROCESS YOUR DOCUMENTS
    # ======================================
    print(f"\nLooking for documents in: {DOCUMENT_FOLDER}")
    
    # Find all documents in the folder
    doc_extensions = ['.pdf', '.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls', '.png', '.jpg', '.jpeg']
    documents = []
    
    for ext in doc_extensions:
        documents.extend(Path(DOCUMENT_FOLDER).glob(f"*{ext}"))
    
    if not documents:
        print(f"\n⚠️  No documents found in {DOCUMENT_FOLDER}")
        print(f"Please add some files (PDF, Word, images, etc.) to this folder and run again.")
        print("\nSupported formats:")
        print("  - PDFs")
        print("  - Word documents (.docx, .doc)")
        print("  - PowerPoint (.pptx, .ppt)")
        print("  - Excel (.xlsx, .xls)")
        print("  - Images (.png, .jpg, .jpeg)")
        return
    
    print(f"Found {len(documents)} document(s):")
    for doc in documents:
        print(f"  - {doc.name}")
    
    # Process each document
    for doc in documents:
        print(f"\n📄 Processing: {doc.name}")
        try:
            await rag.process_document_complete(
                file_path=str(doc),
                output_dir=OUTPUT_FOLDER,
                parse_method="auto"
            )
            print(f"✅ Successfully processed: {doc.name}")
        except Exception as e:
            print(f"❌ Error processing {doc.name}: {str(e)}")
    
    # ======================================
    # STEP 4: ASK QUESTIONS
    # ======================================
    print("\n" + "=" * 60)
    print("ASKING QUESTIONS")
    print("=" * 60)
    
    # Example questions
    questions = [
        "What is the main topic of these documents?",
        "Summarize the key points.",
        "What are the most important findings or conclusions?",
    ]
    
    for question in questions:
        print(f"\n❓ Question: {question}")
        print("-" * 60)
        try:
            answer = await rag.aquery(question, mode="hybrid")
            print(f"💡 Answer: {answer}\n")
        except Exception as e:
            print(f"❌ Error: {str(e)}\n")
    
    # ======================================
    # INTERACTIVE MODE
    # ======================================
    print("\n" + "=" * 60)
    print("INTERACTIVE MODE - Ask your own questions!")
    print("(Type 'quit' or 'exit' to stop)")
    print("=" * 60)
    
    while True:
        try:
            question = input("\n❓ Your question: ").strip()
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye!")
                break
            
            if not question:
                continue
            
            print("Thinking...")
            answer = await rag.aquery(question, mode="hybrid")
            print(f"\n💡 Answer: {answer}")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {str(e)}")


if __name__ == "__main__":
    # Check if API key is set
    if not OPENAI_API_KEY or OPENAI_API_KEY == "your-api-key-here":
        print("=" * 60)
        print("⚠️  PLEASE SET YOUR API KEY FIRST!")
        print("=" * 60)
        print("\nOption 1: Edit this file and set OPENAI_API_KEY")
        print("Option 2: Set environment variable:")
        print("  Windows: set OPENAI_API_KEY=your-key-here")
        print("  Linux/Mac: export OPENAI_API_KEY=your-key-here")
        print("\nFor local LLMs (LM Studio, Ollama, etc.):")
        print("  Also set BASE_URL to your local server URL")
        print("=" * 60)
    else:
        asyncio.run(main())
