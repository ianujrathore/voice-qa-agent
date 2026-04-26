# Voice Q&A Agent

A production-grade voice-powered document Q&A system. Upload PDFs and ask questions using your voice or text. Get spoken answers powered by AI.

```
Voice Input → Whisper (STT) → RAG Pipeline → Gemini → gTTS → Spoken Answer
                                    ↓
                              Qdrant + PDF
```

## Features

- **Voice Input**: Record questions using your microphone
- **PDF Processing**: Upload and index PDF documents
- **Semantic Search**: Find relevant content using vector embeddings
- **AI Answers**: Generate accurate answers with Gemini LLM
- **Voice Output**: Listen to answers with text-to-speech
- **Beautiful UI**: Claude-inspired warm, accessible design

## Tech Stack

| Component | Technology | Cost |
|-----------|------------|------|
| Speech-to-Text | OpenAI Whisper (local) | Free |
| Text-to-Speech | gTTS | Free |
| LLM + Embeddings | Gemini API | Free tier |
| Vector Database | Qdrant Cloud | Free tier |
| PDF Storage | Supabase Storage | Free tier |
| Web Framework | FastAPI | Free |

## Quick Start

### 1. Copy environment template

**macOS / Linux:**
```bash
cp .env.example .env
```
**Windows:**
```cmd
copy .env.example .env
```

### 2. Configure API Keys

Edit `.env` with your credentials:

```env
# Required - Get from https://makersuite.google.com/app/apikey
GEMINI_API_KEY=your_gemini_api_key

# Required - Sign up at https://cloud.qdrant.io (free)
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your_qdrant_api_key

# Required - Sign up at https://supabase.com (free)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
```

### 3. Run the Application

**macOS / Linux:**
```bash
./run.sh
```

**Windows:**
```cmd
run.bat
```

**Any platform (Python only):**
```bash
python setup.py
```

**Docker (any platform):**
```bash
./run.sh docker        # macOS/Linux
docker-compose up      # Windows
```

### 4. Open in Browser

Visit [http://localhost:8000](http://localhost:8000)

> **Important:** Always use `localhost:8000`, not `0.0.0.0:8000`.
> Browsers only allow microphone access on `localhost` or HTTPS.

## Usage

### Upload Documents

1. Click or drag a PDF to the upload zone
2. Wait for processing (extraction, chunking, indexing)
3. Document is ready for questions

### Ask Questions

**Voice Mode:**
1. Click the microphone button
2. Speak your question
3. Click again to stop
4. Listen to the answer

**Text Mode:**
1. Switch to "Text" tab
2. Type your question
3. Press Enter or click "Ask"
4. Listen to or read the answer

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/pdf/upload` | POST | Upload PDF document |
| `/pdf/query` | POST | Text query (no voice) |
| `/pdf/stats` | GET | Collection statistics |
| `/voice/query` | POST | Voice query with audio response |
| `/voice/transcribe` | POST | Transcribe audio only |
| `/voice/synthesize` | POST | Text to speech only |

Full API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Project Structure

```
Annu_voice_qa_agent/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings & configuration
│   ├── api/routes/          # API endpoints
│   │   ├── health.py        # Health checks
│   │   ├── pdf.py           # PDF upload & query
│   │   └── voice.py         # Voice Q&A
│   ├── services/            # Core services
│   │   ├── speech_to_text.py   # Whisper STT
│   │   ├── text_to_speech.py   # gTTS
│   │   ├── pdf_processor.py    # PDF parsing
│   │   ├── rag_engine.py       # RAG pipeline
│   │   └── storage.py          # Supabase storage
│   ├── models/              # Pydantic schemas
│   └── utils/               # Helpers
├── static/                  # Frontend assets
│   ├── index.html           # Main page
│   ├── css/styles.css       # Claude-inspired styles
│   └── js/app.js            # Frontend logic
├── tests/                   # Test suite
├── .env.example             # Environment template
├── requirements.txt         # Python dependencies
├── Dockerfile               # Docker image
├── docker-compose.yml       # Docker Compose
└── run.sh                   # Run script
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key | Required |
| `QDRANT_URL` | Qdrant Cloud URL | Required |
| `QDRANT_API_KEY` | Qdrant API key | Required |
| `SUPABASE_URL` | Supabase project URL | Required |
| `SUPABASE_KEY` | Supabase anon key | Required |
| `WHISPER_MODEL` | Whisper model size | `base` |
| `EMBEDDING_MODEL` | Gemini embedding model | `gemini-embedding-exp-03-07` |
| `LLM_MODEL` | Gemini LLM model | `gemini-2.0-flash` |
| `CHUNK_SIZE` | Text chunk size | `1000` |
| `TOP_K_CHUNKS` | Chunks to retrieve | `5` |

### Whisper Models

| Model | Size | Speed | Accuracy |
|-------|------|-------|----------|
| `tiny` | 39M | Fastest | Lower |
| `base` | 74M | Fast | Good |
| `small` | 244M | Medium | Better |
| `medium` | 769M | Slow | High |
| `large` | 1.5G | Slowest | Highest |

## Development

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run with hot reload
uvicorn app.main:app --reload
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app
```

### Code Formatting

```bash
black app/ tests/
isort app/ tests/
```

## Free Tier Limits

| Service | Free Tier |
|---------|-----------|
| Gemini API | 1M tokens/min, 1500 req/day |
| Qdrant Cloud | 1GB RAM, 4GB disk forever |
| Supabase | 1GB storage, 2GB bandwidth/month |
| gTTS | Unlimited |
| Whisper | Local, unlimited |

## Troubleshooting

### Microphone Blocked / Not Secure
Always open the app at `http://localhost:8000`, **not** `http://0.0.0.0:8000`.
Browsers block microphone access on any non-localhost HTTP origin.

### FFmpeg Not Found
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Windows
winget install ffmpeg
# or download from https://ffmpeg.org/download.html
```

### Whisper Download Slow
First run downloads the model (~150MB for base). Be patient.

### Supabase Bucket Error
Create the bucket manually in Supabase dashboard if auto-creation fails.

## License

MIT License - See LICENSE file

## Credits

- [OpenAI Whisper](https://github.com/openai/whisper) - Speech recognition
- [Google Gemini](https://ai.google.dev/) - LLM & embeddings
- [Qdrant](https://qdrant.tech/) - Vector database
- [gTTS](https://github.com/pndurette/gTTS) - Text-to-speech
- Design inspired by [Anthropic Claude](https://claude.ai)
