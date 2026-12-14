# RideWise Assist

**An AI-powered customer support assistant for RideWise vehicle rentals.**

RideWise Assist is a conversational AI application designed to help customers and support agents retrieve information about vehicle bookings, payments, damage reports, rental policies, and operational data.

The application combines a FastAPI backend, SQLite database, policy document retrieval, and OpenAI API to generate context-aware responses.

## Features

### 1. Conversational chat interface
- Interactive web-based chat interface.
- Markdown-formatted responses, including tables, headings, and lists.
- Start a new conversation without ending the current session.
- End the current session when required.

### 2. Role-based sessions

The application supports two roles:

**Customer**
- Start a session using a customer ID.
- View personal booking information.
- View payment and refund information.
- View damage reports associated with their bookings.
- Ask questions about RideWise policies.

**Support Agent**
- Access aggregated operational information.
- View booking, payment, vehicle, and damage-report status summaries.
- Ask questions using available operational data and policy documents.

### 3. Database integration
The application uses SQLite to store and retrieve structured RideWise data imported from an Excel workbook.

Database tables:

| Table | Description |
|---|---|
| customers | Customer information |
| vehicles | Vehicle details and availability status |
| bookings | Rental booking records |
| payments | Payments, deposits, penalties, and refunds |
| damage_reports | Vehicle damage and claim records |

### 4. Policy document retrieval
- Extracts text from RideWise PDF policy documents.
- Splits documents into searchable text chunks.
- Retrieves relevant passages based on the user's question.
- Uses retrieved passages as context for AI-generated responses.
- Provides policy source information where available.

### 5. AI-powered responses
The OpenAI API generates responses using:
- The user's question.
- Relevant database records.
- Retrieved policy document passages.
- Role-specific instructions and response constraints.

The assistant is instructed not to invent booking, payment, customer, or policy information.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Backend framework | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Data processing | Pandas |
| Excel import | OpenPyXL |
| PDF extraction | pypdf |
| AI integration | OpenAI API |
| Session management | Starlette SessionMiddleware |
| Markdown rendering | Marked.js |
| HTML sanitization | DOMPurify |
| Server | Uvicorn |

## Project Structure

```text
ridewise/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── llm_service.py
│   ├── policy_retriever.py
│   │
│   └── static/
│       └── index.html
│
├── data/
│   ├── raw/
│   │   ├── ridewise_data.xlsx
│   │   └── policies/
│   │       ├── 01_Rental_Agreement_and_Terms.pdf
│   │       ├── 02_Cancellation_and_Refund_Policy_v1.pdf
│   │       ├── 03_Cancellation_and_Refund_Policy_v2.pdf
│   │       ├── 04_Late_Return_and_Damage_Penalty_Schedule.pdf
│   │       └── 05_EV_User_Guide_and_FAQ.pdf
│   │
│   ├── processed/
│   │   └── policies/
│   │       └── Extracted policy text files
│   │
│   └── database/
│       └── ridewise.db
│
├── scripts/
│   ├── import_data.py
│   ├── extract_policies.py
│   └── test_openai.py
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Prerequisites

Install the following before running the application:

- Python 3.10 or higher
- pip
- OpenAI API key
- RideWise Excel workbook
- RideWise policy PDF documents

## Installation and Setup

### 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd ridewise
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

Activate it:

**Linux / WSL:**

```bash
source .venv/bin/activate
```

**Windows:**

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-6-luna
SESSION_SECRET=replace_with_a_long_random_secret
```

Do not commit your `.env` file or expose your API key publicly.

### 5. Add the source data

Place the Excel workbook here:

```text
data/raw/ridewise_data.xlsx
```

Place the policy PDF files here:

```text
data/raw/policies/
```

### 6. Import Excel data into SQLite

Run:

```bash
python scripts/import_data.py
```

This script reads the Excel workbook, creates the SQLite database, and imports the records into their corresponding tables.

Expected database location:

```text
data/database/ridewise.db
```

### 7. Extract policy documents

Run:

```bash
python scripts/extract_policies.py
```

The script extracts text from PDF files and saves the processed text under:

```text
data/processed/policies/
```

### 8. Start the application

Run:

```bash
uvicorn app.main:app --reload
```

The application will be available at:

**Web interface:**

http://127.0.0.1:8000/ui

**API documentation:**

http://127.0.0.1:8000/docs

**Health check:**

http://127.0.0.1:8000/health

## Application Workflow

```text
             User
               |
               v
       Web Chat Interface
               |
               v
        FastAPI Backend
               |
               v
       Session Validation
               |
          +----+----+
          |         |
          v         v
       Customer   Support Agent
          |         |
          v         v
     Customer     Operational
      Records      Summary
          |         |
          +----+----+
               |
               v
       Policy Retrieval
               |
               v
        Relevant Context
               |
               v
          OpenAI API
               |
               v
        Generated Answer
               |
               v
         Chat Interface
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Root endpoint |
| GET | `/health` | Application health check |
| GET | `/ui` | Web chat interface |
| POST | `/session/start` | Start a customer or agent session |
| GET | `/session` | Get current session details |
| POST | `/session/end` | End the current session |
| GET | `/customer/profile` | Retrieve customer profile |
| GET | `/customer/bookings` | Retrieve customer bookings |
| GET | `/customer/payments` | Retrieve customer payments |
| GET | `/customer/damage-reports` | Retrieve customer damage reports |
| GET | `/agent/summary` | Retrieve operational summaries |
| POST | `/chat` | Submit a question to the AI assistant |

## Security and Access Control

The backend validates the active session and role before providing data.

- Customer endpoints require a customer session.
- Agent endpoints require an agent session.
- Customer database queries are filtered using the customer ID associated with the session.
- The AI receives only the records retrieved for the active role.
- Sensitive customer fields are excluded from the customer-facing context.
- The application uses session cookies to maintain session state.

**Important:** The current customer-ID selection mechanism is intended for demonstration. It is not production authentication. A production deployment must implement verified customer and agent authentication, secure session configuration, and appropriate access controls.

## Data Validation

The initial Excel import was validated for:

- Duplicate primary keys.
- Invalid foreign-key references.
- Missing values.
- Successful record insertion.

Initial imported records:

| Table | Imported records |
|---|---:|
| Customers | 200 |
| Vehicles | 60 |
| Bookings | 1,800 |
| Payments | 3,289 |
| Damage reports | 80 |
| **Total** | **5,429** |

Foreign-key validation completed with no reported violations.

## Current Limitations

- Policy retrieval uses keyword-based matching rather than semantic vector search.
- Multiple versions of a policy document may require effective-date and supersession validation before providing a definitive answer.
- The current application does not implement production-grade authentication.
- New Conversation clears the displayed chat but does not implement persistent conversation history.
- Agent access currently uses an aggregated operational summary rather than a complete operational analytics interface.
- The application requires an active internet connection for OpenAI API requests and frontend CDN libraries.

## Future Improvements

- Implement verified authentication for customers and support agents.
- Add semantic search using embeddings and a vector database.
- Introduce policy version management and effective-date validation.
- Add persistent conversation history and follow-up context.
- Expand operational analytics for support agents.
- Add automated unit and integration tests.
- Implement production deployment, HTTPS, logging, and monitoring.

## Running