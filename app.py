#!/usr/bin/env python
"""
Flask Web Application for RAG-Anything
A user-friendly web interface for document upload and querying
"""

import os
import asyncio
import json
import uuid
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import tempfile
import shutil

from flask import Flask, request, render_template, jsonify, send_from_directory, session
from flask_cors import CORS
from werkzeug.utils import secure_filename

# RAG-Anything imports
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc
from raganything import RAGAnything, RAGAnythingConfig

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'
CORS(app)

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# Configuration
UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', './uploads')
STORAGE_FOLDER = os.getenv('WORKING_DIR', './rag_storage')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', "")
OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', None)

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STORAGE_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_FILE_SIZE', 500 * 1024 * 1024))  # Default 500MB

# Supported file extensions
ALLOWED_EXTENSIONS = {
    'pdf', 'jpg', 'jpeg', 'png', 'bmp', 'tiff', 'tif', 'gif', 'webp',
    'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'txt', 'md'
}

# Global RAG instance
rag_instance: Optional[RAGAnything] = None
processing_status: Dict[str, Any] = {}
# Conversation history storage (in production, use a proper database)
conversation_histories: Dict[str, list] = {}


def run_async_task(coro):
    """Helper function to run async tasks in a separate thread with clean event loop"""
    def run_in_thread():
        try:
            # Ensure we start with a clean event loop
            try:
                # Close any existing loop in this thread
                try:
                    existing_loop = asyncio.get_running_loop()
                    if existing_loop and not existing_loop.is_closed():
                        existing_loop.close()
                except RuntimeError:
                    # No running loop, which is fine
                    pass
            except RuntimeError:
                # No existing loop, which is fine
                pass
            
            # Create a fresh event loop with specific policies for better compatibility
            if hasattr(asyncio, 'WindowsSelectorEventLoopPolicy'):
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Set loop to be more forgiving with debugging and timeouts
            if hasattr(loop, 'set_debug'):
                loop.set_debug(False)
            
            # Run the coroutine
            loop.run_until_complete(coro)
            
        except Exception as e:
            print(f"Error in async task: {e}")
            import traceback
            traceback.print_exc()
        finally:
            try:
                # Clean up the loop
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = None
                    
                if loop and not loop.is_closed():
                    # Cancel all remaining tasks
                    pending = asyncio.all_tasks(loop)
                    for task in pending:
                        task.cancel()
                    # Give tasks a chance to clean up
                    if pending:
                        loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
                    loop.close()
            except Exception as cleanup_error:
                print(f"Error during loop cleanup: {cleanup_error}")
    
    thread = threading.Thread(target=run_in_thread)
    thread.daemon = True
    thread.start()


def allowed_file(filename):
    """Check if the file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_file_icon(extension):
    """Get appropriate icon for file extension"""
    icons = {
        'pdf': '📄', 'doc': '📝', 'docx': '📝', 'ppt': '📊', 'pptx': '📊',
        'xls': '📊', 'xlsx': '📊', 'txt': '📄', 'md': '📄',
        'jpg': '🖼️', 'jpeg': '🖼️', 'png': '🖼️', 'bmp': '🖼️',
        'tiff': '🖼️', 'tif': '🖼️', 'gif': '🖼️', 'webp': '🖼️'
    }
    return icons.get(extension.lower(), '📄')


async def initialize_rag():
    """Initialize RAG instance with OpenAI configuration"""
    global rag_instance
    
    if rag_instance is not None:
        return rag_instance
    
    # Create RAGAnything configuration
    config = RAGAnythingConfig(
        working_dir=STORAGE_FOLDER,
        parser="mineru",
        parse_method="auto",
        enable_image_processing=True,
        enable_table_processing=True,
        enable_equation_processing=True,
        max_concurrent_files=1,  # Reduce concurrency to avoid event loop conflicts
    )

    # Define LLM model function
    def llm_model_func(prompt, system_prompt=None, history_messages=[], **kwargs):
        return openai_complete_if_cache(
            "gpt-4o-mini",
            prompt,
            system_prompt=system_prompt,
            history_messages=history_messages,
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_BASE_URL,
            **kwargs,
        )

    # Define vision model function for image processing
    def vision_model_func(
        prompt, system_prompt=None, history_messages=[], image_data=None, messages=None, **kwargs
    ):
        # If messages format is provided (for multimodal VLM enhanced query), use it directly
        if messages:
            return openai_complete_if_cache(
                "gpt-4o",
                "",
                system_prompt=None,
                history_messages=[],
                messages=messages,
                api_key=OPENAI_API_KEY,
                **kwargs,
            )
        # Traditional single image format
        elif image_data:
            return openai_complete_if_cache(
                "gpt-4o",
                "",
                system_prompt=None,
                history_messages=[],
                messages=[
                    {"role": "system", "content": system_prompt}
                    if system_prompt
                    else None,
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_data}"
                                },
                            },
                        ],
                    }
                    if image_data
                    else {"role": "user", "content": prompt},
                ],
                api_key=OPENAI_API_KEY,
                base_url=OPENAI_BASE_URL,
                **kwargs,
            )
        # Pure text format
        else:
            return llm_model_func(prompt, system_prompt, history_messages, **kwargs)

    # Define embedding function
    embedding_func = EmbeddingFunc(
        embedding_dim=3072,
        max_token_size=8192,
        func=lambda texts: openai_embed(
            texts,
            model="text-embedding-3-large",
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_BASE_URL,
        ),
    )

    # Define rerank function for better retrieval quality
    async def rerank_model_func(*args, **kwargs):
        """
        Async rerank function using OpenAI's text similarity
        Compatible with LightRAG's expected function signature
        Returns list of dictionaries with 'index' and 'relevance_score' keys
        """
        try:
            from openai import OpenAI
            import numpy as np
            
            # Extract parameters from kwargs (LightRAG uses keyword arguments)
            query = kwargs.get('query', '')
            chunks = kwargs.get('documents', kwargs.get('chunks', []))
            top_n = kwargs.get('top_n', len(chunks) if chunks else 0)
            
            # Validate inputs
            if not chunks:
                print(f"Rerank: No documents found, returning empty list")
                return []
            
            if not query:
                print(f"Rerank: No query found, returning original documents with indices")
                # Return original order with indices
                result = [{'index': i, 'relevance_score': 1.0} for i in range(min(len(chunks), top_n))]
                return result
                
            print(f"Rerank: Processing {len(chunks)} documents with query: {query[:100]}... (top_n: {top_n})")
                
            # Extract text content from chunks/documents
            passages = []
            for chunk in chunks:
                if hasattr(chunk, 'content'):
                    passages.append(chunk.content)
                elif hasattr(chunk, 'text'):
                    passages.append(chunk.text)
                elif isinstance(chunk, str):
                    passages.append(chunk)
                elif isinstance(chunk, dict):
                    # Handle chunk as dictionary
                    content = chunk.get('content', chunk.get('text', str(chunk)))
                    passages.append(content)
                else:
                    passages.append(str(chunk))
            
            if not passages:
                print("Rerank: No valid passages extracted, returning original indices")
                result = [{'index': i, 'relevance_score': 1.0} for i in range(min(len(chunks), top_n))]
                return result
                
            client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)
            
            # Get query embedding
            query_embedding = client.embeddings.create(
                input=query,
                model="text-embedding-3-large"
            ).data[0].embedding
            
            # Calculate scores for each passage
            scores = []
            for i, passage in enumerate(passages):
                if not passage or len(passage.strip()) == 0:
                    scores.append((i, 0.0))
                    continue
                    
                passage_embedding = client.embeddings.create(
                    input=passage[:8000],  # Limit text length for embedding
                    model="text-embedding-3-large"
                ).data[0].embedding
                
                # Calculate cosine similarity
                score = np.dot(query_embedding, passage_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(passage_embedding)
                )
                scores.append((i, score))
            
            # Sort by score (descending)
            scores.sort(key=lambda x: x[1], reverse=True)
            
            # Apply top_n limit if specified
            if top_n > 0:
                scores = scores[:top_n]
            
            # Return list of dictionaries with index and relevance_score
            result = [{'index': idx, 'relevance_score': score} for idx, score in scores]
            
            print(f"Rerank: Successfully reranked {len(result)} documents (limited to top {top_n})")
            print(f"Rerank: Returning format with indices and relevance_scores")
            
            return result
            
        except Exception as e:
            print(f"Rerank error: {e}")
            print(f"Args: {args}")
            print(f"Kwargs: {kwargs}")
            import traceback
            traceback.print_exc()
            # Fallback: return original indices with dummy scores
            chunks = kwargs.get('documents', kwargs.get('chunks', []))
            top_n = kwargs.get('top_n', len(chunks) if chunks else 0)
            if chunks:
                result = [{'index': i, 'relevance_score': 1.0} for i in range(min(len(chunks), top_n))]
                return result
            return []

    # Initialize RAGAnything with rerank functionality properly configured
    # The built-in rerank in LightRAG requires either:
    # 1. A rerank_model_func in lightrag_kwargs, OR
    # 2. enable_rerank=False in query parameters
    # Since we want rerank enabled, we'll provide a rerank function
    lightrag_kwargs = {
        "rerank_model_func": rerank_model_func,  # Enable built-in rerank functionality
    }
    
    rag_instance = RAGAnything(
        config=config,
        llm_model_func=llm_model_func,
        vision_model_func=vision_model_func,
        embedding_func=embedding_func,
        lightrag_kwargs=lightrag_kwargs,
    )
    
    # Force initialization of the internal LightRAG instance
    storage_path = Path(STORAGE_FOLDER)
    if storage_path.exists() and any(storage_path.iterdir()):
        try:
            # Call the internal method to ensure LightRAG is properly initialized
            result = await rag_instance._ensure_lightrag_initialized()
            if result.get("success"):
                print(f"✅ Successfully initialized RAG with existing storage at {STORAGE_FOLDER}")
            else:
                print(f"⚠️ Warning: Failed to initialize with existing storage: {result.get('error')}")
        except Exception as e:
            print(f"⚠️ Warning: Could not initialize with existing storage: {e}")
    else:
        print(f"📁 No existing storage found at {STORAGE_FOLDER}, will create new storage when documents are processed")
    
    return rag_instance


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_files():
    """Handle file uploads"""
    try:
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        uploaded_files = []
        
        for file in files:
            if file.filename == '':
                continue
                
            if file and allowed_file(file.filename):
                # Create secure filename
                original_filename = secure_filename(file.filename)
                file_extension = original_filename.rsplit('.', 1)[1].lower()
                
                # Create document-specific folder
                doc_name = original_filename.rsplit('.', 1)[0]
                doc_folder = os.path.join(app.config['UPLOAD_FOLDER'], doc_name)
                os.makedirs(doc_folder, exist_ok=True)
                
                # Save file
                file_path = os.path.join(doc_folder, original_filename)
                file.save(file_path)
                
                # Store file info
                file_info = {
                    'id': str(uuid.uuid4()),
                    'filename': original_filename,
                    'doc_name': doc_name,
                    'file_path': file_path,
                    'size': os.path.getsize(file_path),
                    'extension': file_extension,
                    'icon': get_file_icon(file_extension),
                    'uploaded_at': datetime.now().isoformat(),
                    'processed': False
                }
                
                uploaded_files.append(file_info)
            else:
                return jsonify({'error': f'File type not allowed: {file.filename}'}), 400
        
        return jsonify({
            'success': True,
            'files': uploaded_files,
            'message': f'Successfully uploaded {len(uploaded_files)} file(s)'
        })
        
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@app.route('/process/<file_id>', methods=['POST'])
def process_document(file_id):
    """Process a document with RAG-Anything"""
    try:
        # Get file info from request
        file_info = request.json
        if not file_info or 'file_path' not in file_info:
            return jsonify({'error': 'Invalid file information'}), 400
        
        file_path = file_info['file_path']
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        # Update processing status
        processing_status[file_id] = {
            'status': 'processing',
            'message': 'Initializing document processing...',
            'progress': 0
        }
        
        # Start processing in background
        run_async_task(process_document_async(file_id, file_path))
        
        return jsonify({
            'success': True,
            'message': 'Document processing started',
            'file_id': file_id
        })
        
    except Exception as e:
        processing_status[file_id] = {
            'status': 'error',
            'message': f'Processing failed: {str(e)}',
            'progress': 0
        }
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500


async def process_document_async(file_id: str, file_path: str):
    """Asynchronously process document with RAG-Anything"""
    import time
    start_time = time.time()
    
    try:
        # Force fresh RAG instance for each processing task to avoid event loop issues
        global rag_instance
        rag_instance = None  # Reset to ensure fresh initialization
        
        # Initialize RAG with fresh event loop
        rag = await initialize_rag()
        
        # Update status
        processing_status[file_id] = {
            'status': 'processing',
            'message': 'Parsing document content...',
            'progress': 25,
            'start_time': start_time
        }
        
        # Create output directory for this document
        output_dir = os.path.join('./output', Path(file_path).stem)
        os.makedirs(output_dir, exist_ok=True)
        
        # Update status
        processing_status[file_id] = {
            'status': 'processing',
            'message': 'Processing multimodal content... (images, tables, equations)',
            'progress': 50,
            'start_time': start_time
        }
        
        # Process the document with error handling for large files
        try:
            await rag.process_document_complete(
                file_path=file_path,
                output_dir=output_dir,
                parse_method="auto"
            )
        except Exception as process_error:
            # Check if it's an event loop error and retry with a different approach
            error_msg = str(process_error)
            if "event loop" in error_msg.lower() or "priorityqueue" in error_msg.lower():
                print(f"Event loop error detected during processing, attempting retry...")
                # Force complete reset of the RAG instance
                rag_instance = None
                
                # Try a simpler processing approach
                processing_status[file_id] = {
                    'status': 'processing',
                    'message': 'Retrying with simplified processing...',
                    'progress': 60,
                    'start_time': start_time
                }
                
                # Re-initialize with fresh state
                rag = await initialize_rag()
                
                # Try processing again
                await rag.process_document_complete(
                    file_path=file_path,
                    output_dir=output_dir,
                    parse_method="auto"
                )
            else:
                # Re-raise if it's a different kind of error
                raise process_error
        
        # Update status
        processing_status[file_id] = {
            'status': 'processing',
            'message': 'Building knowledge graph...',
            'progress': 75,
            'start_time': start_time
        }
        
        # Final status update
        elapsed_time = time.time() - start_time
        processing_status[file_id] = {
            'status': 'completed',
            'message': f'Document processed successfully! (Total time: {elapsed_time:.1f}s)',
            'progress': 100,
            'start_time': start_time,
            'elapsed_time': elapsed_time
        }
        
    except Exception as e:
        elapsed_time = time.time() - start_time if 'start_time' in locals() else 0
        processing_status[file_id] = {
            'status': 'error',
            'message': f'Processing failed: {str(e)} (After {elapsed_time:.1f}s)',
            'progress': 0,
            'elapsed_time': elapsed_time
        }


@app.route('/status/<file_id>')
def get_processing_status(file_id):
    """Get processing status for a file"""
    status = processing_status.get(file_id, {
        'status': 'unknown',
        'message': 'No processing status found',
        'progress': 0
    })
    return jsonify(status)


@app.route('/test_rag')
def test_rag_system():
    """Test endpoint to check if RAG system is working"""
    try:
        # Check if storage directory exists and has content
        storage_path = Path(STORAGE_FOLDER)
        if not storage_path.exists():
            return jsonify({
                'status': 'no_storage',
                'message': 'Storage directory not found. No documents processed yet.'
            })
        
        # Check for specific RAG storage files
        rag_files = {
            'docs': 'kv_store_full_docs.json',
            'chunks': 'kv_store_text_chunks.json', 
            'entities': 'kv_store_full_entities.json',
            'relations': 'kv_store_full_relations.json',
            'vdb_chunks': 'vdb_chunks.json'
        }
        
        file_status = {}
        total_size = 0
        for name, filename in rag_files.items():
            file_path = storage_path / filename
            if file_path.exists():
                size = file_path.stat().st_size
                file_status[name] = {'exists': True, 'size': size}
                total_size += size
            else:
                file_status[name] = {'exists': False, 'size': 0}
        
        # Check uploads directory
        uploads_path = Path(UPLOAD_FOLDER)
        uploaded_files = []
        if uploads_path.exists():
            for doc_folder in uploads_path.iterdir():
                if doc_folder.is_dir():
                    for file in doc_folder.iterdir():
                        if file.is_file():
                            uploaded_files.append(str(file.name))
        
        return jsonify({
            'status': 'ok',
            'storage_path': str(storage_path),
            'storage_files': file_status,
            'total_storage_size': total_size,
            'uploaded_files': uploaded_files,
            'has_processed_docs': total_size > 0,
            'message': f'Storage size: {total_size} bytes, Uploaded files: {len(uploaded_files)}'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error checking RAG system: {str(e)}'
        })


@app.route('/query', methods=['POST'])
def query_documents():
    """Query processed documents with conversation context"""
    try:
        data = request.json
        query_text = data.get('query', '').strip()
        query_mode = data.get('mode', 'hybrid')
        session_id = data.get('session_id', 'default')  # Get session ID for conversation tracking
        
        if not query_text:
            return jsonify({'error': 'Query text is required'}), 400
        
        # Start query processing in background
        query_id = str(uuid.uuid4())
        session['current_query'] = query_id
        
        run_async_task(process_query_async(query_id, query_text, query_mode, session_id))
        
        return jsonify({
            'success': True,
            'query_id': query_id,
            'session_id': session_id,
            'message': 'Query processing started'
        })
        
    except Exception as e:
        return jsonify({'error': f'Query failed: {str(e)}'}), 500


async def process_query_async(query_id: str, query_text: str, mode: str, session_id: str = 'default'):
    """Asynchronously process query with conversation context"""
    start_time = time.time()  # Start timing
    
    try:
        # Force fresh RAG instance for each query to avoid event loop issues
        global rag_instance, conversation_histories
        rag_instance = None  # Reset to ensure fresh initialization
        
        # Initialize RAG with fresh event loop
        rag = await initialize_rag()
        
        # Update processing status
        processing_status[query_id] = {
            'status': 'processing',
            'message': 'Searching knowledge base...',
            'progress': 50,
            'start_time': start_time
        }
        
        # Check if the storage directory has any content
        storage_path = Path(STORAGE_FOLDER)
        has_content = False
        if storage_path.exists():
            # Check for specific RAG storage files
            rag_files = ['kv_store_full_docs.json', 'kv_store_text_chunks.json', 'vdb_chunks.json']
            has_content = any((storage_path / f).exists() and (storage_path / f).stat().st_size > 0 for f in rag_files)
        
        if not has_content:
            # No processed documents found
            result = f"I couldn't find any processed documents to search through. To get started:\n\n1. 📁 Upload documents using the upload area above\n2. ⚙️ Click the 'Process' button for each document\n3. ⏱️ Wait for processing to complete (watch the timer!)\n4. 💬 Then ask your questions\n\nI need processed documents in my knowledge base to answer your questions!"
        else:
            try:
                # Get conversation history for this session
                if session_id not in conversation_histories:
                    conversation_histories[session_id] = []
                
                conversation_history = conversation_histories[session_id]
                
                # Build context-aware query with conversation history
                if conversation_history:
                    # Limit context to last 10 exchanges to prevent token overflow
                    recent_history = conversation_history[-10:]
                    
                    # Create context-aware prompt
                    context_prompt = "Previous conversation context:\n"
                    for i, exchange in enumerate(recent_history):
                        context_prompt += f"Q{i+1}: {exchange['question']}\n"
                        context_prompt += f"A{i+1}: {exchange['answer'][:200]}...\n\n"  # Truncate long answers
                    
                    # Combine context with current query
                    enhanced_query = f"{context_prompt}\nCurrent question: {query_text}\n\nPlease answer the current question, taking into account the conversation context above. If the current question refers to something mentioned earlier (like 'it', 'that', 'the document', etc.), use the context to understand what is being referenced."
                    
                    # Perform query with context
                    result = await rag.aquery(enhanced_query, mode=mode)
                else:
                    # First query in conversation - no context needed
                    result = await rag.aquery(query_text, mode=mode)
                
                # Check if result is empty or indicates no relevant content
                if not result or result.strip() == "":
                    result = f"I couldn't find specific information about '{query_text}' in the processed documents. Try:\n\n• Using different keywords\n• Being more specific in your question\n• Processing more relevant documents\n• Using a different query mode (try 'Global' or 'Naive')"
                else:
                    # Store this exchange in conversation history
                    conversation_histories[session_id].append({
                        'question': query_text,
                        'answer': result,
                        'timestamp': datetime.now().isoformat()
                    })
                    
                    # Keep only last 20 exchanges to prevent memory issues
                    if len(conversation_histories[session_id]) > 20:
                        conversation_histories[session_id] = conversation_histories[session_id][-20:]
                
            except Exception as query_error:
                # Handle specific query errors
                error_msg = str(query_error)
                print(f"Query error: {error_msg}")  # Log for debugging
                
                if "Event loop is closed" in error_msg or "No LightRAG instance" in error_msg:
                    result = f"I encountered a connection issue while searching. This usually happens when multiple queries are run in sequence.\n\nTry:\n• Refreshing the page and asking your question again\n• Using a different query mode\n• Reprocessing your documents if the issue persists\n\nThe system is designed to handle this automatically on the next query."
                else:
                    result = f"I encountered an error while searching: {error_msg}\n\nTry:\n• Processing more documents\n• Using a simpler query\n• Checking that documents processed successfully"
        
        # Calculate processing time
        end_time = time.time()
        processing_time = round(end_time - start_time, 2)
        
        # Format time in a more user-friendly way
        if processing_time < 1:
            time_formatted = f"{int(processing_time * 1000)}ms"
        elif processing_time < 60:
            time_formatted = f"{processing_time}s"
        else:
            minutes = int(processing_time // 60)
            seconds = round(processing_time % 60, 1)
            time_formatted = f"{minutes}m {seconds}s"
        
        # Store result
        processing_status[query_id] = {
            'status': 'completed',
            'message': 'Query completed successfully',
            'progress': 100,
            'result': result,
            'query': query_text,
            'mode': mode,
            'session_id': session_id,
            'timestamp': datetime.now().isoformat(),
            'processing_time': processing_time,
            'processing_time_formatted': time_formatted
        }
        
    except Exception as e:
        print(f"Process query error: {e}")  # Log for debugging
        end_time = time.time()
        processing_time = round(end_time - start_time, 2)
        
        # Format time in a more user-friendly way
        if processing_time < 1:
            time_formatted = f"{int(processing_time * 1000)}ms"
        elif processing_time < 60:
            time_formatted = f"{processing_time}s"
        else:
            minutes = int(processing_time // 60)
            seconds = round(processing_time % 60, 1)
            time_formatted = f"{minutes}m {seconds}s"
        
        processing_status[query_id] = {
            'status': 'error',
            'message': f'Query failed: {str(e)}',
            'progress': 0,
            'processing_time': processing_time,
            'processing_time_formatted': time_formatted
        }


@app.route('/clear_conversation/<session_id>', methods=['POST'])
def clear_conversation(session_id):
    """Clear conversation history for a session"""
    try:
        global conversation_histories
        if session_id in conversation_histories:
            del conversation_histories[session_id]
        
        return jsonify({
            'success': True,
            'message': 'Conversation history cleared'
        })
        
    except Exception as e:
        return jsonify({'error': f'Failed to clear conversation: {str(e)}'}), 500


@app.route('/conversation_history/<session_id>')
def get_conversation_history(session_id):
    """Get conversation history for a session"""
    try:
        global conversation_histories
        history = conversation_histories.get(session_id, [])
        
        return jsonify({
            'success': True,
            'history': history,
            'count': len(history)
        })
        
    except Exception as e:
        return jsonify({'error': f'Failed to get conversation history: {str(e)}'}), 500


@app.route('/query_status/<query_id>')
def get_query_status(query_id):
    """Get query processing status"""
    status = processing_status.get(query_id, {
        'status': 'unknown',
        'message': 'No query status found',
        'progress': 0
    })
    return jsonify(status)


@app.route('/files')
def list_uploaded_files():
    """List all uploaded files"""
    try:
        files = []
        if os.path.exists(UPLOAD_FOLDER):
            for doc_folder in os.listdir(UPLOAD_FOLDER):
                doc_path = os.path.join(UPLOAD_FOLDER, doc_folder)
                if os.path.isdir(doc_path):
                    for filename in os.listdir(doc_path):
                        file_path = os.path.join(doc_path, filename)
                        if os.path.isfile(file_path):
                            file_extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
                            files.append({
                                'id': str(uuid.uuid4()),
                                'filename': filename,
                                'doc_name': doc_folder,
                                'file_path': file_path,
                                'size': os.path.getsize(file_path),
                                'extension': file_extension,
                                'icon': get_file_icon(file_extension),
                                'uploaded_at': datetime.fromtimestamp(os.path.getctime(file_path)).isoformat()
                            })
        
        return jsonify({'files': files})
        
    except Exception as e:
        return jsonify({'error': f'Failed to list files: {str(e)}'}), 500


if __name__ == '__main__':
    print("🚀 Starting RAG-Anything Web Interface...")
    print(f"📁 Upload folder: {os.path.abspath(UPLOAD_FOLDER)}")
    print(f"🗃️ Storage folder: {os.path.abspath(STORAGE_FOLDER)}")
    print("🌐 Server will be available at: http://localhost:5000")
    print("🔑 OpenAI API Key configured:", "✅" if OPENAI_API_KEY else "❌")
    
    if not OPENAI_API_KEY:
        print("⚠️  Warning: No OpenAI API key found. Please set OPENAI_API_KEY environment variable.")
    
    try:
        port = int(os.getenv('FLASK_PORT', 5000))
        host = os.getenv('FLASK_HOST', '0.0.0.0')
        debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
        
        app.run(debug=debug, host=host, port=port)
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        sys.exit(1)
