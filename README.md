# 💈 HairGlow AI – Enterprise E-Commerce Agent & Admin Dashboard

HairGlow AI is a stateful, agentic conversational AI ecosystem designed to automate customer support, personalized product recommendations, and end-to-end transactional order fulfillment for hair care brands. 

The system couples a multi-agent orchestration workflow built on **LangGraph** with a **Streamlit** administrative control center, utilizing the **Model Context Protocol (MCP)** to seamlessly connect LLM decision engine with persistent storage layers including **PostgreSQL** for relational order tracking and **ChromaDB** for vector retrieval (RAG).

---

## 🌟 Key Features

* **Model Context Protocol (MCP) Integration:** Implements MCP servers to establish a standardized, secure interface between LLM agents and backend resources (PostgreSQL querying, dynamic catalog lookup, and order state management), replacing ad-hoc tool calls with structured protocol interactions.
* **Context-Aware RAG Recommendations:** Leverages vector similarity search over dynamic catalog embeddings to answer queries and suggest targeted products based on specific hair concerns.
* **State-Preserving Multi-Agent Workflows:** Built with LangGraph to seamlessly handle state recovery, intent routing, fallback nodes, and context retention across multi-turn conversations.
* **Transactional Slot-Filling & Invoicing:** Dynamically extracts missing order parameters (item, quantity, location, contact number) step-by-step and generates real-time transactional order invoices directly in chat.
* **Administrative Control Center:** A feature-rich Streamlit dashboard providing full control over catalog management, inventory alerts, customer insights, order statuses, and dynamic RAG PDF uploads.
* **Production-Ready Architecture:** Fully containerized with Docker and Docker Compose for seamless local orchestration and serverless/cloud deployment.

---

## 🛠️ Tech Stack & Architecture

| Component | Technologies Used |
| :--- | :--- |
| **Agent Orchestration** | Python, LangChain, LangGraph |
| **Context & Tool Integration** | **Model Context Protocol (MCP)** |
| **LLM Engine & Embeddings** | OpenAI APIs, ChromaDB, FAISS |
| **Databases & Caching** | PostgreSQL (`psycopg2`), Redis |
| **Admin Dashboard** | Streamlit |
| **Containerization & Deployment** | Docker, Docker Compose |
| **Messaging Channel** | Telegram Bot API |

---

## 🔌 Model Context Protocol (MCP) Architecture

The platform utilizes **Model Context Protocol (MCP)** as the standard communication layer connecting the LangGraph orchestration engine with external data infrastructure:

* **Database MCP Server:** Exposes controlled PostgreSQL tools for checking live product inventory, customer record retrieval, and order insertion without hardcoding direct query logic inside agent prompts.
* **RAG & Knowledge MCP Server:** Provides unified endpoints for querying vector embeddings (ChromaDB) and injecting dynamically extracted context into conversation frames.
* **Separation of Concerns:** Decouples core LLM reasoning logic from data fetching mechanisms, improving maintainability, security, and scalability.

---

## 🖥️ Admin Dashboard Modules

| Module | Description & Capabilities |
| :--- | :--- |
| **Overview** | Real-time executive metrics (Products, Customers, Orders, Inventory) alongside automated low-stock alerts (< 10 units). |
| **Products & Stock** | Tabular catalog management allowing live inventory tracking, category filtering, and CRUD operations. |
| **Customers** | Aggregates user profile metadata, tracking hair types, identified concerns, and contact details collected during chat sessions. |
| **Orders** | Interactive order fulfillment table displaying order items, pricing breakdown, and real-time status updates (e.g., *Confirmed*, *Shipped*, *Delivered*). |
| **RAG Knowledge Base** | Enables direct PDF uploading to automatically extract text, generate vector embeddings, and update the chatbot's knowledge dynamically. |

---

# 🤖 Telegram Bot Integration Details
Service Execution: The Telegram bot operates as a dedicated service inside its own Docker container (hairglow_telegram), leveraging long polling via the Telegram Bot API to process user messages asynchronously.

Stateful Sessions: Incoming Telegram user messages are linked to unique session IDs managed by LangGraph and persisted in Redis and PostgreSQL, guaranteeing context retention across multiple conversations.

Automated Action Pipeline: When a user interacts on Telegram, the bot dynamically determines intent, queries RAG vector databases for product knowledge, checks stock levels via MCP PostgreSQL tools, and builds transactional orders seamlessly in chat.


## 🚀 Getting Started

### Prerequisites
* [Docker](https://www.docker.com/) & Docker Compose installed.
* OpenAI API Key.
* Telegram Bot Token.

### Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/walaaabusweas/hairglow-RAG-chatbot.git](https://github.com/walaaabusweas/hairglow-RAG-chatbot.git)
   cd hairglow-ai





  