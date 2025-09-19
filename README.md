# 🌊 Samudhraa AI Oceanographic Query System

An intelligent RAG (Retrieval-Augmented Generation) system for oceanographic data analysis, featuring natural language query processing, SQL generation, and intelligent insights.

## 🚀 **System Overview**

This system provides intelligent query processing for oceanographic data with the following capabilities:

- **Natural Language Queries** → **SQL Generation** → **PostgreSQL Execution**
- **Intelligent Result Processing** with text summaries and visualizations
- **ChromaDB Integration** for RAG context retrieval
- **Dynamic Threshold Learning** for "high/low" value queries
- **Error Recovery Intelligence** with helpful suggestions
- **Streamlit UI** for easy testing and interaction

## 📊 **Intelligence Features**

### ✅ **Highly Intelligent Components**
- **SQL Query Generation**: Uses Qwen2.5-3B LLM for natural language understanding
- **Result Processing**: Dynamic text summarization with statistical insights
- **Query Orchestrator**: End-to-end pipeline coordination with error handling
- **ChromaDB Integration**: Context-aware RAG retrieval

### 🧠 **Intelligent Capabilities**
- **Dynamic Thresholds**: Automatically determines reasonable thresholds (e.g., "high temperature" → `temperature > 25°C`)
- **Context-Aware Summaries**: Generates insights based on data characteristics
- **Regional Intelligence**: Automatically identifies ocean regions (Arabian Sea, Bay of Bengal, etc.)
- **Temporal Analysis**: Understands seasonal patterns and time periods
- **Error Recovery**: Provides intelligent suggestions for failed queries

## 🛠️ **Installation & Setup**

### Prerequisites
- Python 3.10+
- PostgreSQL database
- HuggingFace account (for model access)
- ChromaDB account (for vector storage)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Environment Setup
Create a `.env` file in the project root:
```env
CHROMA_API_KEY=your_chroma_api_key
HUGGINGFACE_TOKEN=your_huggingface_token
```

### 3. Database Setup
Ensure PostgreSQL is running and create the database:
```sql
CREATE DATABASE argo_db;
CREATE USER Afrah WITH PASSWORD 'Afrah#27';
GRANT ALL PRIVILEGES ON DATABASE argo_db TO Afrah;
```

### 4. Data Ingestion
Run the data ingestion pipeline to populate your database:
```bash
python pipelines/data_db_process_pipeline.py
```

## 🚀 **Usage**

### Option 1: Streamlit UI (Recommended for Testing)
```bash
# Terminal 1: Start FastAPI server
python main.py

# Terminal 2: Start Streamlit UI
streamlit run streamlit_ui.py
```
Open http://localhost:8501 in your browser.

### Option 2: FastAPI Endpoints
```bash
# Start the server
python main.py
```

Access the API at http://localhost:8000

#### Key Endpoints:
- `GET /health` - System health check
- `POST /query` - Process natural language queries
- `GET /query/suggestions` - Get query suggestions
- `GET /data/stats` - Get data statistics

#### Example API Usage:
```python
import requests

# Process a query
response = requests.post("http://localhost:8000/query", json={
    "query": "Show me ocean data with high temperature",
    "use_sql": True
})

result = response.json()
print(result["results"]["processed_results"]["text_summary"])
```

### Option 3: Direct Python Usage
```python
from query_orchestrator import QueryOrchestrator

orchestrator = QueryOrchestrator()
result = orchestrator.process_query("Show me ocean data with high temperature", use_sql=True)
```

## 🧪 **Testing**

### Comprehensive System Test
```bash
python test_intelligent_system.py
```

This will test all system components and verify intelligent features.

### Individual Component Tests
```bash
# Test SQL execution
python pipelines/sql_execution_pipeline.py

# Test result processing
python pipelines/result_processing_pipeline.py

# Test data ingestion
python pipelines/data_db_process_pipeline.py
```

## 📈 **System Architecture**

```
User Query → Query Orchestrator → SQL Generation → PostgreSQL → Result Processing → ChromaDB → Response
     ↓              ↓                    ↓              ↓              ↓              ↓
Natural Language → Analysis → SQL Query → Data → Summary + Viz → Context → Intelligent Response
```

### Key Components:

1. **Query Orchestrator** (`query_orchestrator.py`)
   - Coordinates the entire pipeline
   - Handles both SQL and semantic search modes
   - Manages error recovery and logging

2. **SQL Generation Pipeline** (`sql_query_generator_pipeline.py`)
   - Converts natural language to SQL
   - Uses Qwen2.5-3B LLM for intelligence
   - Handles complex multi-intent queries

3. **SQL Execution Pipeline** (`sql_execution_pipeline.py`)
   - Executes SQL queries against PostgreSQL
   - Handles connection management and error recovery
   - Returns structured results

4. **Result Processing Pipeline** (`result_processing_pipeline.py`)
   - Generates intelligent text summaries
   - Creates visualization-ready data
   - Stores results in ChromaDB for RAG

5. **Query Handler Pipeline** (`query_handler_pipeline.py`)
   - Handles semantic search queries
   - Generates intelligent query text
   - Provides error recovery suggestions

## 🎯 **Example Queries**

The system supports various types of intelligent queries:

### Data Retrieval
- "Show me ocean data with high temperature"
- "Find salinity data from the Arabian Sea"
- "Get temperature measurements from platform 53555"

### Statistical Analysis
- "What is the average salinity in the Bay of Bengal?"
- "Find the maximum temperature recorded"
- "Calculate the minimum depth measurements"

### Trend Analysis
- "Show temperature trends over the last 2 years"
- "Analyze salinity patterns in the Indian Ocean"
- "Find seasonal variations in ocean data"

### Platform-Specific
- "Show me data from platform 53555"
- "Track the trajectory of float 12345"
- "Compare data from different platforms"

### Spatial Queries
- "Compare temperature between Arabian Sea and Bay of Bengal"
- "Find data in the southern Indian Ocean region"
- "Show salinity distribution across different latitudes"

## 🔧 **Configuration**

### Model Configuration
The system uses Qwen2.5-3B-Instruct model. To change the model, edit `support/model_schema_loader.py`:
```python
model_id = "your-preferred-model"  # Change this line
```

### Database Configuration
Update connection details in `pipelines/sql_execution_pipeline.py`:
```python
postgres_conn = {
    "dbname": "your_database",
    "user": "your_user",
    "password": "your_password",
    "host": "your_host",
    "port": "your_port"
}
```

### ChromaDB Configuration
Update ChromaDB settings in `pipelines/result_processing_pipeline.py`:
```python
chroma_client = chromadb.CloudClient(
    api_key=your_api_key,
    tenant=your_tenant,
    database=your_database
)
```

## 📊 **Performance & Monitoring**

### Health Check
```bash
curl http://localhost:8000/health
```

### Data Statistics
```bash
curl http://localhost:8000/data/stats
```

### Query Performance
The system logs processing times and provides performance metrics through the API.

## 🐛 **Troubleshooting**

### Common Issues:

1. **"API Not Connected"**
   - Ensure FastAPI server is running: `python main.py`
   - Check if port 8000 is available

2. **"HuggingFace Token Required"**
   - Run: `huggingface-cli login`
   - Or set `HUGGINGFACE_TOKEN` in environment

3. **"PostgreSQL Connection Failed"**
   - Check if PostgreSQL is running
   - Verify database credentials and permissions
   - Ensure database `argo_db` exists

4. **"ChromaDB Connection Failed"**
   - Verify `CHROMA_API_KEY` in `.env` file
   - Check ChromaDB service status

5. **"No Data Found"**
   - Run data ingestion: `python pipelines/data_db_process_pipeline.py`
   - Check if data exists in PostgreSQL

### Debug Mode
Enable debug logging by setting:
```python
logging.basicConfig(level=logging.DEBUG)
```

## 🚀 **Production Deployment**

### Docker Deployment
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "main.py"]
```

### Environment Variables
```env
CHROMA_API_KEY=your_production_key
HUGGINGFACE_TOKEN=your_production_token
POSTGRES_HOST=your_production_db_host
POSTGRES_PASSWORD=your_production_password
```

## 📚 **API Documentation**

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🤝 **Contributing**

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 **License**

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 **Acknowledgments**

- **Qwen Team** for the excellent language model
- **ChromaDB** for vector database capabilities
- **FastAPI** for the robust API framework
- **Streamlit** for the intuitive UI framework

---

**🌊 Built with ❤️ for Oceanographic Research**
