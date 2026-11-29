# 📄 Personal AI RAG Assistant – Document Intelligence System

A production-ready Retrieval-Augmented Generation (RAG) application that lets you upload multiple PDF documents, index them into a local FAISS vector database using Hugging Face embeddings, and ask grounded questions powered by Google Gemini with exact PDF name and page-number citations.

---

## ✨ Features

- **Multi-PDF Upload & Extraction**: Upload multiple PDFs and extract text page-by-page using `PyPDF`.
- **Semantic Chunking**: Splits text into overlapping chunks using LangChain's `RecursiveCharacterTextSplitter`.
- **Local Vector Database**: Generates embeddings with Hugging Face `SentenceTransformers` (`all-MiniLM-L6-v2`) and persists them in `FAISS`.
- **Grounded Gemini Answers**: Uses the official `google-genai` SDK (`gemini-2.5-flash`) with strict context-only prompting. If the answer isn't in your documents, it clearly tells you.
- **Source Citations**: Displays the exact source PDF filename and page number(s) for every answer.
- **Document Management**: View all indexed PDFs with chunk counts, delete individual PDFs, or clear the entire knowledge base.
- **Chat History**: Persistent session chat history with a one-click Clear Chat option.

---

## 🏗️ Project Architecture

```text
personal-ai-rag-assistant/
├── app.py                     # Streamlit entry point
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variable template
├── .env                       # Local secrets (gitignored)
├── .gitignore                 # Git ignore rules
├── README.md                  # Project documentation
├── config/
│   ├── __init__.py
│   └── settings.py            # Env & Streamlit secrets config
├── core/
│   ├── __init__.py
│   ├── document_processor.py  # PyPDF extraction & chunking
│   ├── embeddings.py          # Hugging Face embeddings
│   ├── vector_store.py        # FAISS index & document registry
│   ├── llm_service.py         # Google Gemini API wrapper
│   └── rag_pipeline.py        # End-to-end RAG orchestrator
├── ui/
│   ├── __init__.py
│   ├── sidebar.py             # Upload, Document Manager, Clear Chat
│   └── chat.py                # Chat UI & source citations
├── utils/
│   ├── __init__.py
│   ├── logger.py              # Structured logging
│   └── exceptions.py          # Custom exception hierarchy
└── data/
    ├── uploads/               # Uploaded PDFs (gitignored)
    └── faiss_index/           # Persisted FAISS index (gitignored)