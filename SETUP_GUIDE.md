# RAG-Anything Web Interface Setup Guide

## 🚀 Quick Setup

### Prerequisites
- Python 3.9 or higher
- OpenAI API key (already configured in the code)

### Installation Steps

1. **Navigate to the project directory**
   ```bash
   cd "c:\Users\Usman Tariq\Desktop\RAG-Anything"
   ```

2. **Start the web interface** (easiest method)
   ```bash
   # Option 1: Use the launcher script (recommended)
   python run_web_interface.py
   
   # Option 2: Use the batch file (Windows)
   start_web_interface.bat
   
   # Option 3: Run directly
   python app.py
   ```

3. **Open your browser**
   Navigate to: http://localhost:5000

## 📖 How to Use

### Step 1: Upload Documents
1. Visit http://localhost:5000
2. Drag and drop files into the upload area, or click "Select Files"
3. Supported formats: PDF, DOC, DOCX, PPT, PPTX, XLS, XLSX, JPG, PNG, TXT, MD, etc.
4. Files are automatically organized by document name

### Step 2: Process Documents
1. Click the "Process" button next to uploaded files
2. Monitor real-time processing progress
3. The system will:
   - Parse document structure with MinerU
   - Extract multimodal content (images, tables, equations)
   - Build knowledge graph representations

### Step 3: Query Your Documents
1. Choose a query mode:
   - **🔍 Hybrid** (recommended): Best overall performance
   - **📍 Local**: Focus on immediate context
   - **🌐 Global**: Search entire knowledge base
   - **💡 Naive**: Simple text matching

2. Type your question in the chat interface
3. Get AI-powered responses based on your processed documents

## 📁 File Organization

The system automatically creates organized storage:

```
RAG-Anything/
├── uploads/                    # Original uploaded files
│   ├── document1/             # Files organized by name
│   ├── document2/
│   └── ...
├── rag_storage/               # RAG knowledge base
├── output/                    # Parsed content
└── templates/                 # Web interface templates
```

## 🔧 Configuration

### OpenAI API Key
The API key is pre-configured in `app.py`. If you need to change it:
```python
OPENAI_API_KEY = "your-new-api-key-here"
```

### Processing Settings
Modify `RAGAnythingConfig` in `app.py`:
```python
config = RAGAnythingConfig(
    working_dir="./rag_storage",
    parser="mineru",                    # or "docling"
    parse_method="auto",                # "auto", "ocr", or "txt"
    enable_image_processing=True,
    enable_table_processing=True,
    enable_equation_processing=True,
)
```

## 🧪 Testing the System

Use the included test document:
1. Upload `sample_test_document.md`
2. Process it
3. Try these sample queries:
   - "What are the key features mentioned?"
   - "Show me the technical specifications table"
   - "What mathematical equations are included?"
   - "Summarize the main points of this document"

## 🎯 Query Mode Guide

### 🔍 Hybrid Mode (Recommended)
- Combines vector similarity and graph traversal
- Best for complex questions requiring context
- Example: "How do the technical specifications relate to the key features?"

### 📍 Local Mode
- Focuses on immediate context and local relationships
- Good for specific detail questions
- Example: "What is the accuracy of the MinerU parser?"

### 🌐 Global Mode
- Searches across the entire knowledge base
- Best for broad questions
- Example: "What are all the technologies mentioned?"

### 💡 Naive Mode
- Simple text-based search
- Fastest but least sophisticated
- Example: "Find mentions of GPT-4o"

## 🛠 Troubleshooting

### Common Issues

1. **Web interface won't start**
   - Check Python is in PATH
   - Run: `python run_web_interface.py`
   - Check port 5000 is not in use

2. **File upload fails**
   - Check file size (max 500MB)
   - Verify file format is supported
   - Check disk space

3. **Processing takes too long**
   - Large files need more time
   - Check internet connection for API calls
   - Monitor progress in web interface

4. **Query returns no results**
   - Ensure documents are processed first
   - Try different query modes
   - Check if content is relevant to query

### Debug Information
- Check browser console for frontend errors
- Monitor terminal output for backend logs
- Enable Flask debug mode for detailed errors

## 🔒 Security Notes

⚠️ **Important for Production Use:**
- The interface runs on all network interfaces (0.0.0.0:5000)
- Implement authentication for production
- Use HTTPS in production environments
- Store API keys in environment variables
- Validate all file uploads

## 📊 Performance Tips

### For Large Documents:
- Process files individually rather than in batches
- Monitor system memory usage
- Use "auto" parse method for best results

### For Better Query Results:
- Use descriptive, specific questions
- Try different query modes
- Include context in your questions
- Process related documents together

## 🆘 Support

If you encounter issues:
1. Check this setup guide
2. Review the troubleshooting section
3. Check the main RAG-Anything documentation
4. Verify all dependencies are installed correctly

## 🎉 Success Indicators

You'll know everything is working when:
- ✅ Web interface loads at http://localhost:5000
- ✅ Files upload successfully
- ✅ Processing completes with progress indicators
- ✅ Queries return relevant responses
- ✅ No errors in browser console or terminal

Happy document processing! 🚀
