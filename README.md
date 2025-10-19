# Samsung Phone Advisor

A smart assistant for Samsung smartphone recommendations using **RAG + Multi-Agent** architecture.

## 🚀 Quick Start

```bash
# 1. Setup environment
cp .env.example .env
# Edit .env and add your OpenAI API key

# 2. Install dependencies
pip install -r requirements.txt

# 3. Populate database  
python scripts/populate_database.py

# 4. Start API server  
python run.py api

# 5. Test the system
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare Samsung Galaxy S23 Ultra and S24 Ultra"}'
```

Visit `http://localhost:8000/docs` for interactive API documentation.

## ⚙️ Configuration

### Environment Setup

1. **Copy environment template**:
```bash
cp .env.example .env
```

2. **Add your OpenAI API key** to `.env`:
```bash
OPENAI_API_KEY=your_openai_api_key_here
```

3. **Optional: Configure database** (defaults to SQLite):
```bash
DATABASE_URL=sqlite:///samsung_phones.db
```

## 💬 API Usage

Single endpoint handles all Samsung phone queries:

```bash
# Ask questions
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "Best Samsung phone under $500?"}'

# Compare models  
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare Galaxy S23 vs S24 cameras"}'
```

**Response format:**
```json
{
  "answer": "AI-generated response with specifications and recommendations"
}
```

## 🧪 Testing

Test the system using the interactive API documentation at `http://localhost:8000/docs`.

## 🏗️ Architecture

- **RAG System**: ChromaDB + sentence transformers for semantic search
- **Multi-Agent**: DataExtractor + ReviewGenerator for intelligent analysis  
- **Database**: SQLite/PostgreSQL with Samsung phone specifications
- **API**: FastAPI with single `/ask` endpoint

## 📄 License

MIT License