# 🚚 UltraShip TMS - Logistics AI Bot

An intelligent AI-powered chatbot for analyzing logistics and transportation documents. Upload PDFs, DOCX, or TXT files and ask questions in natural language.

## Features

- **📄 Document Processing** - Supports PDF, DOCX, and TXT files
- **💬 Chat Interface** - Ask questions in natural language
- **🤖 AI-Powered Answers** - Uses GPT-4o-mini via OpenRouter for intelligent responses
- **📦 Auto-Extraction** - Automatically extracts shipment data (shipper, consignee, rates, dates, etc.)
- **🧠 Conversation Memory** - Remembers context from previous messages
- **📊 Multi-Document** - Compare and analyze multiple documents at once

## Quick Start

### 1. Set Up Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.\.venv\Scripts\activate

# Activate (Mac/Linux)
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Key

Create a `.env` file:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

Get your API key from [OpenRouter](https://openrouter.ai/).

### 4. Run the Server

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

## Usage

1. **Upload Documents** - Click "Add File" or drag & drop documents
2. **Ask Questions** - Type questions like:
   - "What is the rate in this document?"
   - "Who is the shipper?"
   - "Compare all documents"
   - "Give me the dispatcher details"
3. **View Shipment Data** - Click "📦 Shipment Data" to see extracted info

## Project Structure

```
logistics_bot/
├── backend/
│   ├── main.py           # FastAPI application
│   ├── rag_engine.py     # AI question answering
│   ├── document_processor.py  # PDF/DOCX/TXT parsing
│   ├── extractor.py      # Shipment data extraction
│   ├── vector_store.py   # ChromaDB vector storage
│   ├── models.py         # Pydantic models
│   └── config.py         # Configuration
├── frontend/
│   ├── index.html        # Chat interface
│   ├── styles.css        # Styling
│   └── app.js            # Frontend logic
├── requirements.txt
└── .env
```

## Tech Stack

- **Backend**: Python, FastAPI, OpenAI SDK, ChromaDB
- **Frontend**: HTML, CSS, JavaScript
- **AI**: GPT-4o-mini via OpenRouter
- **Vector DB**: ChromaDB for semantic search

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/upload` | POST | Upload document |
| `/ask` | POST | Ask question |
| `/extract` | POST | Extract shipment data |
| `/documents` | GET | List documents |
| `/health` | GET | Health check |

