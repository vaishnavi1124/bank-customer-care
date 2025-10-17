💬 **Bank Customer Care AI Assistant**

An AI-powered multi-agent banking assistant that automates customer
support, information retrieval, and account-related responses.\
Built using **FastAPI**, **React**, **CrewAI**, **Pinecone**,
**LangChain**, and **MySQL**, this system integrates multiple
intelligent agents and retrieval systems to provide accurate,
context-aware responses.

------------------------------------------------------------------------

## 🧠 Project Overview

The Bank Customer Care AI Assistant helps financial institutions offer
instant, secure, and personalized customer service using Generative AI.\
The system allows users to:

-   Get answers to banking-related queries.
-   Retrieve personalized data from backend (via FastAPI).
-   Use contextual memory for ongoing conversations.
-   Generate AI-powered responses via CrewAI agents.
-   Use Pinecone vector storage for efficient document retrieval.

------------------------------------------------------------------------

## ⚙️ Tech Stack

  Layer                        Technology Used
  ---------------------------- -----------------------------------------------
  **Frontend**                 React.js (Vite), TailwindCSS, Axios
  **Backend**                  FastAPI, CrewAI, LangChain, OpenAI/Gemini API
  **Database**                 MySQL
  **Vector Store**             Pinecone
  **Authentication**           JWT Tokens
  **Environment Management**   Python Dotenv
  **AI Capabilities**          HuggingFace, CrewAI, Gemini (via API)

------------------------------------------------------------------------

## 🏗️ Architecture Overview

                    ┌──────────────────────┐
                    │    React Frontend    │
                    │  (Chat Interface)    │
                    └──────────┬───────────┘
                               │  REST API (Axios)
                    ┌──────────┴───────────┐
                    │     FastAPI Backend  │
                    │  (CrewAI + LangChain)│
                    └──────────┬───────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
     ┌────────▼─────┐   ┌──────▼───────┐   ┌────▼───────┐
     │   MySQL DB   │   │ Pinecone DB  │   │  AI Models │
     │ Customer Info│   │ Vector Memory│   │ (Gemini, HF)│
     └──────────────┘   └──────────────┘   └────────────┘

------------------------------------------------------------------------

## 🧩 Folder Structure

    Bank-AI-Assistant-Chatbot/
    │
    ├── Backend/
    │   ├── FAST-API-main.py
    │   ├── requirements.txt
    │   ├── .env
    │   ├── database/
    │   │   └── models.py
    │   ├── crewai/
    │   │   └── agents.py
    │   ├── pinecone_integration/
    │   │   └── embeddings.py
    │   └── utils/
    │       └── security.py
    │
    └── Frontend/
        ├── src/
        │   ├── components/
        │   │   └── Chatbot.jsx
        │   ├── pages/
        │   └── App.jsx
        └── package.json

------------------------------------------------------------------------

## 🔑 Environment Variables

Create a `.env` file in your backend root:

    # Backend Configuration
    PORT=8000
    HOST=127.0.0.1

    # Database
    DB_HOST=localhost
    DB_USER=root
    DB_PASSWORD=yourpassword
    DB_NAME=bank_ai

    # AI Integrations
    OPENAI_API_KEY=your_openai_key
    GEMINI_API_KEY=your_gemini_key
    HUGGINGFACE_API_KEY=your_hf_key

    # Pinecone
    PINECONE_API_KEY=your_pinecone_key
    PINECONE_ENV=us-east-1
    PINECONE_INDEX=bank-chat-assistant

------------------------------------------------------------------------

## ⚙️ Backend Setup

``` bash
cd Backend
python -m venv venv
venv\Scripts\activate   # (Windows)
# or
source venv/bin/activate   # (Mac/Linux)

pip install -r requirements.txt
uvicorn FAST-API-main:app --reload
```

------------------------------------------------------------------------

## 💻 Frontend Setup

``` bash
cd Frontend
npm install
npm run dev
```

Then open 👉 <http://localhost:5173/>

------------------------------------------------------------------------

## 🧠 How It Works

1.  **User Query** --- The frontend sends user input to the FastAPI
    backend.\
2.  **CrewAI Processing** --- The CrewAI agent interprets the query
    using LLM (Gemini/OpenAI).\
3.  **Knowledge Retrieval** --- The query context is checked against
    Pinecone embeddings for relevant data.\
4.  **Response Generation** --- LLM combines retrieved data and
    generates a context-aware answer.\
5.  **Frontend Display** --- The chatbot displays the AI-generated
    response.

------------------------------------------------------------------------

## 🔍 API Endpoints

  Endpoint        Method   Description
  --------------- -------- -----------------------------------------------
  `/chat`         POST     Handles AI-powered customer queries
  `/train`        POST     Adds new documents to Pinecone index
  `/customers`    GET      Retrieves customer info from MySQL
  `/auth/login`   POST     Authenticates users with JWT
  `/tts`          POST     Converts text to speech using HuggingFace API

------------------------------------------------------------------------

## 🧠 Example Query Flow

**POST** `/chat`

``` json
{
  "user_id": "CUST001",
  "query": "What is my account balance?"
}
```

**Response:**

``` json
{
  "reply": "Your current account balance is ₹45,200 as of today.",
  "confidence": 0.93
}
```

------------------------------------------------------------------------

## 🛡 Security Features

-   JWT-based authentication for all API routes\
-   Token revocation & validation logic\
-   User role-based access (Customer / Admin)\
-   Secure `.env`-based API keys\
-   HTTPS-ready backend

------------------------------------------------------------------------

## 🚀 Deployment Notes

-   Use **Gunicorn + Uvicorn** for production FastAPI deployment.\
-   Frontend can be hosted on **Vercel**, **Netlify**, or **AWS
    Amplify**.\
-   Use **MySQL on AWS RDS** and **Pinecone Cloud Index** for
    scalability.\
-   Maintain `.env.production` separately for secure keys.

------------------------------------------------------------------------

## 👤 Author

**Vaishnavi Pawar**\
Associate Technical Consultant -- WNS Global Services\
📧 <vaishnavipawar@example.com>\
🌐 LinkedIn
