
# SmartTrace
## Intelligent Requirements Traceability and Verification Gap Analysis System

### Project Overview
SmartTrace is a Django-based web application developed during a technical internship at DRDO CEMILAC, Bengaluru.

The system helps analyze software requirements and test cases, identify possible relationships between them, and detect verification gaps using AI-based similarity analysis.

### Key Features
- Upload Requirements PDF and Test Cases PDF.
- Extract requirements and test cases from uploaded documents.
- Analyze possible requirement-to-test-case relationships using semantic similarity.
- Generate AI-based test case suggestions for requirements with missing or insufficient coverage.
- Identify verification gaps.
- Calculate traceability coverage.
- Generate downloadable PDF analysis reports.
- Use a locally running AI model through Ollama.

### Technologies Used
- Programming Language: Python
- Web Framework: Django
- Frontend: HTML, CSS, JavaScript
- Database: SQLite
- AI/NLP: Sentence Transformers, Ollama
- PDF Processing: PyMuPDF
- Report Generation: ReportLab

### Project Structure
- `config/` – Django project configuration.
- `documents/` – Main application containing project logic.
- `media/` – Uploaded documents.
- `templates/` – HTML templates.
- `requirements.txt` – Python dependencies.
- `manage.py` – Django management utility.

### Installation and Setup

#### Prerequisites
- Python
- Git
- Ollama

#### 1. Clone the repository
```bash
git clone https://github.com/preetimohanty2005-gif/SmartTrace.git
cd SmartTrace
```

#### 2. Create a virtual environment
```bash
python -m venv venv
```

#### 3. Activate the virtual environment (Windows)
```powershell
.\venv\Scripts\Activate.ps1
```

#### 4. Install dependencies
```bash
python -m pip install -r requirements.txt
```

#### 5. Set up Ollama
Install Ollama and download the required model:
```bash
ollama pull qwen3:1.7b
```

#### 6. Apply database migrations
```bash
python manage.py migrate
```

#### 7. Run the development server
```bash
python manage.py runserver
```

Open the following address in your browser:

`http://127.0.0.1:8000/`

### Note
SmartTrace is an internship project and is intended for local development and demonstration. Ollama must be installed and running separately. The required AI embedding model may also be downloaded automatically when the application first uses it.

### Future Scope
- Improve requirement extraction from complex documents.
- Enhance AI-based test case generation.
- Support additional document formats.
- Improve traceability analysis and reporting.
- Add advanced verification coverage metrics.
