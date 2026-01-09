# RAG-Anything Quick Start Guide

## 🚀 How to Run

### Step 1: Set Your API Key

Edit `quick_start.py` and set your OpenAI API key:

```python
OPENAI_API_KEY = "sk-your-key-here"
```

**OR** set it as an environment variable:

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY="sk-your-key-here"
```

**Linux/Mac:**
```bash
export OPENAI_API_KEY="sk-your-key-here"
```

### Step 2: Put Your Files in a Folder

1. Create a folder called `my_documents` (or any name you like)
2. Put your files there:
   - PDFs
   - Word documents (.docx, .doc)
   - PowerPoint (.pptx, .ppt)
   - Excel (.xlsx, .xls)
   - Images (.png, .jpg, .jpeg)

### Step 3: Run the Script

```powershell
# Make sure you're in the venv
.\venv\Scripts\Activate.ps1

# Run the quick start script
python quick_start.py
```

### Step 4: Ask Questions!

The script will:
1. Find all documents in your folder
2. Process them (this may take a few minutes)
3. Ask some example questions
4. Let you ask your own questions interactively

## 📁 Folder Structure

```
RAG-Anything/
├── my_documents/          ← PUT YOUR FILES HERE
│   ├── document1.pdf
│   ├── report.docx
│   └── image.png
├── rag_storage/           ← RAG database (auto-created)
├── output/                ← Processed outputs (auto-created)
├── quick_start.py         ← Run this script
└── venv/                  ← Virtual environment
```

## 💡 Query Modes

RAG-Anything supports different query modes:

- **`naive`**: Simple keyword search
- **`local`**: Local context search
- **`global`**: Global knowledge graph search
- **`hybrid`**: Best of both (recommended)

Change the mode in the query:
```python
answer = await rag.aquery(question, mode="hybrid")
```

## 🔧 Using Local LLMs (LM Studio, Ollama, etc.)

If you want to use a local LLM instead of OpenAI:

1. Start your local LLM server (e.g., LM Studio)
2. Edit `quick_start.py`:
   ```python
   BASE_URL = "http://localhost:1234/v1"  # Your local server URL
   OPENAI_API_KEY = "not-needed"  # Dummy key
   ```

## 📚 Advanced Examples

For more advanced usage, check the `examples/` folder:

- `raganything_example.py` - Full example with multimodal queries
- `batch_processing_example.py` - Process multiple documents at once
- `lmstudio_integration_example.py` - Use with LM Studio
- `enhanced_markdown_example.py` - Advanced markdown processing

## 🎯 Multimodal Queries

You can ask questions with additional context like tables or equations:

```python
# Query with a table
result = await rag.aquery_with_multimodal(
    "Compare this data with the document",
    multimodal_content=[{
        "type": "table",
        "table_data": """Name,Score
                        Test1,95
                        Test2,87""",
        "table_caption": "Test Results"
    }],
    mode="hybrid"
)

# Query with an equation
result = await rag.aquery_with_multimodal(
    "Explain this formula",
    multimodal_content=[{
        "type": "equation",
        "latex": "E = mc^2",
        "equation_caption": "Einstein's equation"
    }],
    mode="hybrid"
)
```

## 🐛 Troubleshooting

### Error: No API key
- Make sure you set `OPENAI_API_KEY` in the script or as an environment variable

### Error: mineru not found
- The package should be installed. If not, run: `pip install mineru[core]`

### Documents not processing
- Check the document format is supported
- Try setting `parse_method="ocr"` for scanned PDFs

### Out of memory
- Process documents one at a time
- Use smaller models if using local LLMs

## 📖 More Information

- Full documentation: [README.md](README.md)
- GitHub: https://github.com/HKUDS/RAG-Anything
- Paper: https://arxiv.org/abs/2510.12323
