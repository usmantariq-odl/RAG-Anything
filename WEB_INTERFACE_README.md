# RAG-Anything Web Interface

A user-friendly web interface for the RAG-Anything multimodal document processing system.

## Features

🚀 **Document Upload & Management**
- Drag & drop file upload
- Support for all document types (PDF, Office docs, images, text files)
- Organized storage by document name
- Real-time processing status

🧠 **AI-Powered Processing**  
- Automatic multimodal content extraction
- Image, table, and equation analysis
- Knowledge graph construction
- Configurable processing pipelines

💬 **Interactive Chat Interface**
- Natural language querying
- Multiple query modes (Hybrid, Local, Global, Naive)
- Real-time response streaming
- Context-aware responses

📊 **Processing Modes**
- **Hybrid**: Best overall performance (recommended)
- **Local**: Focus on local content context
- **Global**: Broad knowledge base search
- **Naive**: Simple text matching

## Supported File Types

- **Documents**: PDF, DOC, DOCX, PPT, PPTX, XLS, XLSX
- **Images**: JPG, JPEG, PNG, BMP, TIFF, GIF, WebP
- **Text**: TXT, MD (Markdown)

## Quick Start

### 1. Install Dependencies

The launcher script will automatically install required web dependencies:

```bash
# Using the launcher (recommended)
python run_web_interface.py
```

Or install manually:
```bash
pip install flask flask-cors werkzeug flask-socketio
```

### 2. Start the Web Interface

```bash
# Option 1: Use the launcher script
python run_web_interface.py

# Option 2: Run directly
python app.py
```

### 3. Open Your Browser

Navigate to: **http://localhost:5000**

## Usage Guide

### Step 1: Upload Documents
1. Click on the upload area or drag files into it
2. Select one or multiple documents
3. Files will be organized by document name in separate folders

### Step 2: Process Documents  
1. Click the "Process" button next to uploaded files
2. Monitor real-time processing status
3. Processing includes:
   - Document parsing with MinerU
   - Multimodal content extraction
   - Knowledge graph construction

### Step 3: Query Your Documents
1. Select a query mode (Hybrid recommended for best results)
2. Type your question in the chat interface
3. Get AI-powered responses based on your documents

## Query Modes Explained

- **🔍 Hybrid**: Combines vector similarity and graph traversal for optimal results
- **📍 Local**: Focuses on immediate context and local relationships  
- **🌐 Global**: Searches across the entire knowledge base
- **💡 Naive**: Simple text-based search and retrieval

## Configuration

### OpenAI API Key
The API key is configured in `app.py`. For production use, consider using environment variables:

```python
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', 'your-default-key')
```

### Storage Locations
- **Uploads**: `./uploads/` - Original uploaded files
- **RAG Storage**: `./rag_storage/` - Processed knowledge base
- **Output**: `./output/` - Parsed document content

### Processing Configuration
Modify the `RAGAnythingConfig` in `app.py` to adjust:
- Parser selection (MinerU or Docling)
- Processing methods (auto, OCR, text)
- Multimodal processing options

## Architecture

```
RAG-Anything Web Interface
├── Flask Web Server (app.py)
├── Frontend (templates/index.html)
├── File Management (/uploads)
├── RAG Processing (/rag_storage) 
└── Document Parsing (/output)
```

## API Endpoints

- `POST /upload` - File upload
- `POST /process/<file_id>` - Process document
- `GET /status/<file_id>` - Processing status
- `POST /query` - Submit query
- `GET /query_status/<query_id>` - Query status
- `GET /files` - List uploaded files

## Troubleshooting

### Common Issues

1. **"Module not found" errors**
   - Run: `pip install -e .` in the RAG-Anything directory
   - Use the launcher script: `python run_web_interface.py`

2. **Processing fails**
   - Check OpenAI API key is valid
   - Ensure MinerU models are downloaded
   - Check file format is supported

3. **Slow processing**
   - Large files take time to process
   - Monitor progress in the web interface
   - Check internet connection for API calls

4. **Memory issues**
   - Large documents may require more RAM
   - Process files individually for large batches
   - Monitor system resources

### Logs and Debugging

- Enable Flask debug mode in `app.py`
- Check browser console for frontend errors
- Monitor terminal output for backend errors

## Security Notes

- The interface runs on all network interfaces (0.0.0.0)
- For production use, implement proper authentication
- Consider HTTPS for production deployments
- Store API keys securely using environment variables

## Contributing

This web interface extends the core RAG-Anything functionality. For core system contributions, see the main project repository.

## License

Same as RAG-Anything core project (MIT License)
