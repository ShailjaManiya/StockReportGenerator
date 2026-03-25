# RAG (Retrieval Augmented Generation) System

Advanced document processing and retrieval system using LangChain, LangGraph, OpenAI embeddings, and ChromaDB.

## Features

- ✅ **Document Upload**: Support for files (PDF, TXT, MD, DOC, DOCX, HTML) and URLs
- ✅ **Intelligent Chunking**: Recursive character text splitting with configurable chunk size and overlap
- ✅ **OpenAI Embeddings**: Uses OpenAI's embedding models (text-embedding-3-small by default)
- ✅ **ChromaDB Vector Store**: Persistent vector database for efficient similarity search
- ✅ **Real-time Status**: WebSocket endpoint for monitoring document processing progress
- ✅ **Background Processing**: Async task processing with status updates
- ✅ **LangChain Integration**: Full LangChain pipeline for document processing

## Architecture

```
Frontend → Upload Document/URL → FastAPI Endpoint
                                    ↓
                            Background Task Manager
                                    ↓
                            Document Processor (LangChain)
                                    ↓
                            [Load → Chunk → Embed → Store]
                                    ↓
                            ChromaDB Vector Store
                                    ↓
                            WebSocket Status Updates
```

## API Endpoints

### 1. Upload Document File

```bash
POST /api/v1/feeder/upload-document
Content-Type: multipart/form-data

Form Data:
- file: (file) - Document file
- title: (optional) - Document title
- description: (optional) - Document description
```

**Response:**
```json
{
  "id": "uuid",
  "source_type": "file",
  "source": "./uploads/uuid.pdf",
  "title": "document.pdf",
  "status": "pending",
  "created_at": "2024-01-01T00:00:00",
  "updated_at": "2024-01-01T00:00:00"
}
```

### 2. Process Document from URL

```bash
POST /api/v1/feeder/process-url
Content-Type: application/json

{
  "source_type": "url",
  "source": "https://example.com/document.html",
  "title": "Document Title",
  "description": "Document description",
  "metadata": {}
}
```

### 3. Get Document Status

```bash
GET /api/v1/feeder/document/{document_id}
```

**Response:**
```json
{
  "id": "uuid",
  "source_type": "file",
  "status": "completed",
  "total_chunks": 150,
  "processed_chunks": 150,
  "progress": 1.0
}
```

### 4. List All Documents

```bash
GET /api/v1/feeder/documents?skip=0&limit=50
```

### 5. WebSocket Status Monitoring

```javascript
// Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/api/v1/feeder/ws/status/{document_id}');

ws.onmessage = (event) => {
  const status = JSON.parse(event.data);
  console.log('Status:', status.status);
  console.log('Progress:', status.progress);
  console.log('Message:', status.message);
  console.log('Processed chunks:', status.processed_chunks, '/', status.total_chunks);
};

// Send ping to keep connection alive
setInterval(() => ws.send('ping'), 30000);
```

**Status Update Format:**
```json
{
  "document_id": "uuid",
  "status": "embedding",
  "progress": 0.65,
  "message": "Embedding chunk 65/100",
  "total_chunks": 100,
  "processed_chunks": 65,
  "error": null
}
```

## Document Processing Flow

1. **Upload/URL Submission**: Document is uploaded or URL is provided
2. **Document Loading**: LangChain loaders extract text from the document
3. **Chunking**: Text is split into chunks using RecursiveCharacterTextSplitter
4. **Embedding**: Each chunk is embedded using OpenAI's embedding model
5. **Storage**: Embeddings are stored in ChromaDB with metadata
6. **Status Updates**: Real-time updates via WebSocket throughout the process

## Status Types

- `pending`: Document queued for processing
- `processing`: Document is being loaded
- `chunking`: Document is being split into chunks
- `embedding`: Chunks are being embedded
- `storing`: Embeddings are being stored in vector DB
- `completed`: Processing completed successfully
- `failed`: Processing failed with error

## Configuration

### Environment Variables

```bash
# OpenAI
OPENAI_API_KEY=your-api-key
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# ChromaDB
CHROMA_DB_PATH=./chroma_db
CHROMA_COLLECTION_NAME=marketfeeder_documents

# Document Processing
CHUNK_SIZE=1000          # Characters per chunk
CHUNK_OVERLAP=200        # Overlap between chunks
```

## Usage Example

### Python Client

```python
import requests
import websocket
import json

# Upload document
files = {'file': open('document.pdf', 'rb')}
data = {'title': 'My Document', 'description': 'Test document'}
response = requests.post('http://localhost:8000/api/v1/feeder/upload-document', 
                        files=files, data=data)
doc = response.json()
document_id = doc['id']

# Monitor via WebSocket
def on_message(ws, message):
    status = json.loads(message)
    print(f"Status: {status['status']}, Progress: {status['progress']:.2%}")

ws = websocket.WebSocketApp(
    f'ws://localhost:8000/api/v1/feeder/ws/status/{document_id}',
    on_message=on_message
)
ws.run_forever()
```

### JavaScript/TypeScript Client

```typescript
// Upload document
const formData = new FormData();
formData.append('file', fileInput.files[0]);
formData.append('title', 'My Document');

const response = await fetch('http://localhost:8000/api/v1/feeder/upload-document', {
  method: 'POST',
  body: formData
});

const doc = await response.json();
const documentId = doc.id;

// Monitor via WebSocket
const ws = new WebSocket(`ws://localhost:8000/api/v1/feeder/ws/status/${documentId}`);

ws.onmessage = (event) => {
  const status = JSON.parse(event.data);
  updateProgressBar(status.progress);
  updateStatusText(status.message);
};
```

## Supported File Types

- **PDF**: `.pdf`
- **Text**: `.txt`, `.md`
- **Word**: `.doc`, `.docx`
- **HTML**: `.html`, `.htm`
- **URLs**: Any accessible URL

## Future Enhancements

- [ ] Qdrant vector store support (self-hosted)
- [ ] Advanced retrieval with LangGraph agents
- [ ] Multi-modal document support (images, tables)
- [ ] Document search and query endpoints
- [ ] Semantic search capabilities
- [ ] Document summarization
- [ ] Batch processing support

## Notes

- Documents are processed asynchronously in the background
- ChromaDB persists embeddings locally in the configured path
- WebSocket connections should handle reconnection logic
- Large documents may take time to process depending on size
- Ensure OpenAI API key has sufficient credits for embeddings

