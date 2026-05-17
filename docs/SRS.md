# **Software Requirements Specification (SRS) & TRD: FOSS-First Intelligent Knowledge Transfer Platform**

## **1\. System Architecture and Component Stack**

This Proof of Concept (POC) utilizes a 100% free, self-hosted, and open-source stack. All components operate on local containerized infrastructure or within developer free-tier limits, ensuring zero software licensing costs.

                                  \+-----------------------+  
                                  |     DUAL FRONTENDS    |  
                                  \+-----------+-----------+  
                                              |  
                     \+------------------------+------------------------+  
                     | (HTTP Requests / JWT Auth)                      | (HTTP Requests / JWT Auth)  
                     v                                                 v  
         \+-----------+-----------+                         \+-----------+-----------+  
         |     User Q\&A Portal   |                         |  Admin Control Panel  |  
         | (Chat / Citations UI) |                         | (Uploads / Sync Config|  
         \+-----------------------+                         \+-----------------------+  
                                              |  
                                              v (Asynchronous API Gateways)  
\+----------------------------------------------------------------------------------+  
|                              FASTAPI BACKEND CORE                                |  
\+----------------------------------------------------------------------------------+  
|  \- JWT Authentication & Session Handlers (SQLite Relational Store)                |  
|  \- Ingestion Loop Orchestrator (Local directory pooling & webhook routes)        |  
|  \- Permission-Aware Retrieval-Augmented Generation (RAG) Engine                  |  
\+---------------------------------+------------------------+-----------------------+  
                                  |                        |  
                                  v                        v  
\+---------------------------------+-------+ \+--------------+-----------------------+  
|        INGESTION ENGINE                 | |         LOCAL DATA ENGINE            |  
\+-----------------------------------------+ \+--------------------------------------+  
| \- Self-Hosted Meeting Bot (Puppeteer)   | | \- SQLite (User DB & Sync State)      |  
| \- Local Faster-Whisper \+ Pyannote       | | \- Qdrant (Local Docker Vector DB)    |  
| \- LangChain Confluence Reader           | | \- Local Ollama (Llama 3 / Mistral)   |  
\+-----------------------------------------+ \+--------------------------------------+

### **1.1 Technical Stack Directory**

| Layer | Component | License / Cost | Role in POC | Citations |
| :---- | :---- | :---- | :---- | :---- |
| **User Frontend** | React (Vite) / Tailwind | MIT (Free) | Chat window for new-hire Q\&A, source citation viewer, and onboarding checklists. |  |
| **Admin Frontend** | React (Vite) / Tailwind | MIT (Free) | Dashboard for file uploads, Confluence integration management, user permissions mapping, and sync history. |  |
| **Backend API** | FastAPI \+ Uvicorn (Python) | MIT (Free) | Asynchronous router managing authentication, API gateways, and RAG execution. | \`\` |
| **Database (Relational)** | SQLite (WAL Mode) | Public Domain (Free) | Lightweight, local database to store user credentials, access tokens, and sync history. | \`\` |
| **Vector Database** | Qdrant (Local Docker) | Apache 2.0 (Free) | Stores 384-dimension embeddings locally with support for pre-filtering queries by metadata. | \`\` |
| **Meeting Capture** | screenappai/meeting-bot | MIT (Free) | Puppeteer-based self-hosted bot that joins Google Meet, Zoom, and Teams to record meeting audio. | \`\` |
| **Speech-to-Text** | Faster-Whisper (large-v3) | MIT (Free) | Local, optimized CTranslate2 transcription engine (runs on CPU/GPU). | \`\` |
| **Speaker Diarization** | Pyannote.audio (v3) | MIT (Free) | Segment-level speaker timeline extraction to identify speaker turns. | \`\` |
| **Embedding Engine** | Sentence-Transformers (all-MiniLM-L6-v2) | Apache 2.0 (Free) | Local, fast 384-dimensional text embedding model. |  |
| **LLM Inference** | Ollama (Llama 3 / Mistral) | MIT (Free) | Runs open-source language models locally on consumer hardware. | \`\` |

## ---

**2\. Authentication, Role-Based Access, and Relational Database Schema**

To protect sensitive corporate documents, the platform applies strict authentication controls. Users and administrators must authenticate to acquire a JSON Web Token (JWT) before accessing the backend API.

                    Login Flow (POST /api/v1/auth/login)  
                                      |  
                                      v  
                      User provides Username & Password  
                                      |  
                                      v  
                Backend checks SQLite hashed credential match  
                                      |  
         \+----------------------------+----------------------------+  
         | (Matches)                                               | (Invalid)  
         v                                                         v  
Generate JWT Token                                          Return HTTP 401  
(Claims: sub, role, user\_sids)                              (Unauthorized)  
         |  
         v  
Returned via Secure HTTP-Only Cookie or Authorization Header

### **2.1 SQLite Schema (System State, Session, and User Security)**

The local SQLite database stores user login details, role scopes, and system log variables. The database is initialized with the following structure:

SQL

\-- SQLite Table Definitions  
CREATE TABLE users (  
    id TEXT PRIMARY KEY,  
    username TEXT UNIQUE NOT NULL,  
    hashed\_password TEXT NOT NULL,  
    role TEXT CHECK(role IN ('admin', 'user')) NOT NULL DEFAULT 'user',  
    created\_at TEXT DEFAULT CURRENT\_TIMESTAMP  
);

CREATE TABLE user\_sids (  
    id INTEGER PRIMARY KEY AUTOINCREMENT,  
    user\_id TEXT NOT NULL,  
    sid TEXT NOT NULL, \-- Normalized SIDs (e.g., 'group\_developers', 'role\_engineer')  
    FOREIGN KEY(user\_id) REFERENCES users(id) ON DELETE CASCADE  
);

CREATE TABLE confluence\_sync\_configs (  
    id TEXT PRIMARY KEY,  
    space\_key TEXT UNIQUE NOT NULL,  
    confluence\_url TEXT NOT NULL,  
    auth\_method TEXT CHECK(auth\_method IN ('pat', 'oauth2')) NOT NULL,  
    encrypted\_token TEXT NOT NULL,  
    sync\_interval\_minutes INTEGER DEFAULT 60,  
    last\_synced\_at TEXT  
);

CREATE TABLE doc\_sync\_state (  
    page\_id TEXT PRIMARY KEY,  
    last\_updated\_timestamp TEXT NOT NULL,  
    content\_hash TEXT NOT NULL  
);

### **2.2 Security Token Mechanics and Role-Based Controls**

Upon a successful login request (POST /api/v1/auth/login), the backend generates a signed JWT access token.

* **Security Context (Claims):**  
  * sub: The user's unique identification string (user\_id).  
  * role: The access scope (admin or user).  
  * user\_sids: The list of assigned Security Identifiers (SIDs) representing the user's groups, roles, and project affiliations (e.g., \["builtin\\\\everyone", "group\_onboarding\_devs"\]). This list is matched against document access tags during search queries to enforce permission controls \[3\].  
* **Token Verification:** Every request to secure API routes is intercepted by a FastAPI authentication dependency. This dependency decodes the token, verifies its expiration, and extracts the security context.

## ---

**3\. Dual Frontend Specifications**

To separate tasks clearly, the platform is divided into two separate frontends: a **User Q\&A Portal** for new hires and an **Admin Control Panel** for managers. Both interfaces connect to the same FastAPI backend API.

\+---------------------------------------------------------------------------------+  
|                                USER Q\&A PORTAL                                  |  
\+---------------------------------------------------------------------------------+  
    \[ Main Chat Area \]                
  \+-------------------------+ \+------------------------------+ \+-----------------+  
  | \- Standup Questions     | | User: "How to deploy auth?"  | | Source          |  
  | \- Environment Setup     | |                              | | Citations     |  
  | \- Architecture Q\&A      | | Bot: "To deploy auth..."     | | \- confluence/ |  
  |                         | |                              | |   setup-guide   |  
  \+-------------------------+ \+------------------------------+ \+-----------------+

\+---------------------------------------------------------------------------------+  
|                              ADMIN CONTROL PANEL                                |  
\+---------------------------------------------------------------------------------+  
  \[ Nav Menu \]  \[ Ingestion Hub \]              \[ Permissions \]  
  \+-----------+ \+------------------------+ \+-------------------+ \+---------------+  
  | \- Upload  | | \- File Dropzone (PDF)  | | \- Confluence: OK  | | \- User: Admin |  
  | \- Sync    | | \- Bot Dispatch Form  | | \- Meeting Sync:   | | \- SIDs:     |  
  | \- Config  | |                        | |   14 Synced       | |   \["dev"\]     |  
  \+-----------+ \+------------------------+ \+-------------------+ \+---------------+

### **3.1 User Onboarding Q\&A Portal**

#### **A. Interactive Chat Interface**

* **Contextual Dialogue Window:** A clean chat interface where users can ask natural-language questions (e.g., *"How do I configure my local database?"* or *"What did the team decide in yesterday's backend standup?"*).  
* **Inline Citations:** Synthesized AI answers display numbered footnote brackets (e.g., \[1\], \[2\]). Clicking a footnote highlights the corresponding item in the citation viewer panel.  
* **Onboarding Checklist Tracker:** A dedicated panel displaying an automated onboarding roadmap generated from project documents, complete with checklist items (e.g., *"Setup Git SSH keys"*, *"Review Architecture Decision Log"*).

#### **B. Slide-Out Citation Viewer**

* When a citation footnote is clicked, this panel reveals the underlying source chunk. It displays the file's path (e.g., confluence://spaces/ENG/pages/102), the document's headings hierarchy, and the exact text snippet used to generate the answer.  
* For meeting transcripts, this panel displays speaker labels along with timestamps, helping users find the exact moment in the recording.

### **3.2 Admin Control Panel**

#### **A. Ingestion Dashboard & Local File Uploader**

* **Drag-and-Drop Ingestion:** Admins can drag and drop PDFs, SOPs, and project manuals. The interface allows files to be tagged with custom permissions (e.g., restricted to specific SIDs) during upload.  
* **Bot Dispatch Manager:** Input fields to enter meeting URLs (Zoom, Teams, or Google Meet). Clicking "Dispatch Bot" launches the local Puppeteer-based recording container to join the call and capture audio \`\`.

#### **B. Confluence Connector Configurator**

* Configuration fields to input the Confluence Base URL, target Space Key, and authentication tokens (Personal Access Tokens or OAuth2 API keys) \[4\].  
* Includes a "Run Sync Now" button to manually trigger the sync pipeline and a schedule selector to set automatic synchronization intervals.

#### **C. User and Permission Management Console**

* **Account Directory:** View and edit all registered user accounts.  
* **SID Mapping Utility:** Assign specific Security Identifiers (SIDs) to user accounts (e.g., mapping a user to group\_billing\_api to grant access to billing-related documentation).

## ---

**4\. Backend Orchestration, Local Bot, and Diarization Pipeline**

The backend manages user sessions, processes files, orchestrates meeting recordings, and handles database interactions.

Incoming Webhook Request (Meeting Concluded)  
                    |  
                    v  
      Locates Local Audio (.wav File)  
                    |  
                    v  
    Run Pyannote Segmenter (Dockerized)  
  Output: \[0.0s \-\> 12.4s\] : Speaker 0 (Alice)  
          \[12.4s \-\> 24.8s\]: Speaker 1 (Bob)  
                    |  
                    v  
    Loop Faster-Whisper on Chunk Iterators  
  Output: "To deploy, configure variables..."  
                    |  
                    v  
  Map Transcripts to Speakers via Overlaps  
                    |  
                    v  
        Assemble Chunks with ACL SIDs  
                    |  
                    v  
          Write to Local Qdrant DB

### **4.1 Local Puppeteer Recording Bot (screenappai/meeting-bot)**

To record Google Meet, Teams, or Zoom meetings without paying third-party SaaS fees, the platform hosts a containerized headless browser bot locally \`\`:

* The backend launches a Docker container containing a Puppeteer script \`\`.  
* The script opens a headless Chromium instance, joins the target meeting URL as a guest participant, and bypasses waiting lobbies \`\`.  
* The browser container records the audio stream using puppeteer-stream and saves the output locally as a high-fidelity .wav or .webm file \`\`.

### **4.2 Local Transcription & Speaker Diarization Pipeline**

Once a recording is complete, the backend triggers an asynchronous pipeline to transcribe and tag the audio \`\`:

1. **Acoustic Diarization:** The audio file is processed through **Pyannote.audio** to identify speaker turns and output millisecond-level timestamps for each segment \`\`:  
   Python  
   \# Example Output

2. **CTranslate2 Transcription:** **Faster-Whisper** processes each segmented audio slice, transcribing speech to text quickly and efficiently \`\`:  
   Python  
   from faster\_whisper import WhisperModel  
   \# Run large-v3 locally with FP16 or INT8 quantization on GPU/CPU  
   model \= WhisperModel("large-v3", device="cpu", compute\_type="int8")

3. **Alignment Engine:** The pipeline merges the outputs from both engines. It maps the transcribed text to individual speaker IDs based on timestamp overlaps, producing a structured, speaker-labeled transcript \`\`.

## ---

**5\. Security-Aware Local Retrieval-Augmented Generation (RAG)**

The retrieval engine matches the user's query against indexed documents, enforcing access controls at the database layer to prevent unauthorized data exposure \[5, 6\].

User Query Submitted \+ Identity SIDs  
                    |  
                    v  
Calculate query vector q (Local all-MiniLM-L6-v2)  
                    |  
                    v  
Build pre-filtering logic inside local Qdrant:  
 (allowed\_sids CONTAINS user\_sid) AND (denied\_sids NOT CONTAINS user\_sid)  
                    |  
                    v  
Qdrant executes ANN Cosine similarity matching:  
       S\_C(q, d) \= (q. d) / (||q|| ||d||)  
                    |  
                    v (Authorized Results Only)  
Rerank candidates using local BAAI/bge-reranker-base  
                    |  
                    v  
Pass top 5 chunks \+ system prompt to Ollama (Llama 3\)  
                    |  
                    v  
Generate response with traceable citations

### **5.1 Permission-Aware Vector Filtering**

When documents are ingested, they are tagged with authorization metadata (allowed\_sids and denied\_sids) representing user access permissions \[3\].

During a query, the system resolves the user's active Security Identifiers (![][image1]) and applies a pre-filtering constraint to the vector search, ensuring unauthorized documents are excluded *before* calculating similarity \[3, 6\]:

![][image2]  
This approach ensures the vector database only evaluates document chunks the user is authorized to view \[3\].

### **5.2 Cosine Similarity Matching**

To calculate semantic similarity within the authorized vector space, the database computes the Cosine Similarity between the query vector ![][image3] and the document chunk vector ![][image4]:

![][image5]

### **5.3 Secure Reranking Boundary**

To prevent unauthorized metadata from leaking into system logs or execution traces, the reranker processes only the pre-filtered results returned by the database \[7\]:

1. **Qdrant Search:** Evaluates similarity on the authorized subset of document chunks, returning the top 20 matches \[7\].  
2. **Local Reranker:** A locally hosted Cross-Encoder model (BAAI/bge-reranker-base) ranks the 20 retrieved candidates and outputs the top 5 most relevant chunks \[7\].  
3. **Local Inference:** The 5 reranked chunks are sent to a locally hosted LLM via **Ollama** or the **Gemini API Free Tier** to generate the final response, complete with inline source citations \`\`.

## ---

**6\. Implementation and Development Roadmap**

This phase-based roadmap utilizes **Google Antigravity** and **Claude Code Agent Teams** to orchestrate development tasks, write code, run unit tests, and verify system functionality autonomously \`\`.

      \[ Google Antigravity Agent Manager \]  
                       |  
                       \+---\> Phase 1: Local Ingest, Transcription, & DB  
                       |  
                       \+---\> Phase 2: Dual Frontends & JWT Login System  
                       |  
                       \+---\> Phase 3: Permission Filtering & Verification  
                       |  
                       v

### **Phase 1: MVP Core (Local Ingestion, Transcription, and Database)**

* **Step 1.1:** Build the local Docker Compose configuration to spin up Qdrant, Ollama, and SQLite \`\`.  
* **Step 1.2:** Configure the local speech processing pipeline. Set up **Faster-Whisper** and **Pyannote.audio** inside a container to transcribe and diarize audio files \`\`.  
* **Step 1.3:** Build the Confluence page ingestion pipeline, converting documents into Markdown format to preserve structure and headings during indexing \[4\].

### **Phase 2: User Interfaces and Authentication (FastAPI, SQLite, and React)**

* **Step 2.1:** Design the FastAPI backend API routes (/auth/login, /upload, /search) and configure password hashing and JWT token generation \`\`.  
* **Step 2.2:** Build the **User Q\&A Portal**, establishing the chat interface, footnote references, and citation panel.  
* **Step 2.3:** Build the **Admin Control Panel**, adding file upload utilities, Confluence configuration forms, and user permission directory lists.

### **Phase 3: Permission Filtering and Automated Verification**

* **Step 3.1:** Implement metadata tagging on document chunks (allowed\_sids and denied\_sids) and configure Qdrant to apply pre-filtering filters during similarity searches \[3\].  
* **Step 3.2:** Deploy Cross-Encoder reranking locally, configuring the pipeline to process only the pre-filtered search results \[7\].  
* **Step 3.3:** Use the **Antigravity Browser Subagent** to run automated end-to-end browser tests \`\`. The agent launches Chromium, logs in as different user roles, submits search queries, and verifies that search results are filtered correctly based on permissions.

[image1]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACsAAAAYCAYAAABjswTDAAACKUlEQVR4Xu2WTYhNYRjH/4yP8VXGsFAYpUkYKYSF0KSmrCzsGIZsMKFmisLGaCZJrCwoC1aSRik1C1yZWShGFmwUC5KvmRpp1Czw//c8d857X27Xzb3XXZxf/brveZ63c5/znPc95wApKSllZQsdoZ/pR/cTHaKZ8VnAXjrsOc3RfFlRZtG1sGJ+uk88tiyYN9djp2AXp/GaIF9RNiAp9n6UC9kJ6/p/JS22XITFPohyIVVXbCY3lcMuVEGx65EU+zDKhexG8cW20KY4SObTPvoiThRiHZJiH0W5kDYU/3y9BGvGn9hPb8XBQtTR70ies/nooYNx8B+4Tg/Hwb/hGqzYH3RVlBMNdJSeiRPOJnqMHvLj6bSLto7PMBbSbthmfYfc/2qkR+hpOi2I/8Zi+hRW8ADdTufA3mQqQB1/Tmf6/JDN9JyPn9F5tIMuoR+yk8g22kun0j2w9T/BczrvPT++QHd4PC9T6Fn6ko4hWcff6Hlan0zN4QB9TU/SlR7TK7kddquFOvUe9j0i9tHbPhbL6Vd6kTbTiUGuIJPpUroAydXnQ13RRb6CdS6L7sZWH2+E7Qt1VWjZHfWxUHEHaT9seWgZlRzt6Ls+1sfNHR+rU29hm1dFaG1qiQgVooJW0+N0Bf1Ca9w3/lty9By9SjthXV3kcW3Ix/QErPO6O5dhu1+xG/QKrGDdPT3CtDduws5ZNibR2XGQzIgDsE5nqQ3Guhh9iqZUlF/2m3S1hbxBPgAAAABJRU5ErkJggg==>

[image2]: <data:image/png;base64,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>

[image3]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAwAAAAYCAYAAADOMhxqAAAAx0lEQVR4XmNgGAXDAugCcQ4QlwGxClSMFYhrgFgKpggEBIB4LRD/B+LHQDwbiM8C8Rwg7oWKm8BVA8FCqOBXBlSTVkDFUTQIIQnuhwlCAchZGBoskQRbYYJQIIckB9egjSQ4CSYIBVg1gELhA1TwCEwQCgyh4igaQCAeKvgXiDOhYnpAfBcqjqEBBPyB+CoDRNMrIL4MxF0MeDTAACcQc0HZ1gxEaEAGJGlwBeJ5DAgNoNh3RFGBBqKAeAEQz4ViEDsMSZ5GAACPuTqBdDC1/QAAAABJRU5ErkJggg==>

[image4]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAwAAAAZCAYAAAAFbs/PAAAA1UlEQVR4XmNgGP6AEYi5gVgciNnQ5DBAJhD/A+L/UGyCKo0JxBggmojWAAIKDCRqkGMgoEEUiHOBOAWIlRnwaACFwDwg/gHE14G4HYhXAvFTBhwaSqGCl4CYGUk8HCpOmQYhIP4EFQQ5BRlYQ8VB2BQmaIskWAYThAKsGhSRBEFOQwbIGsyQJV5BBfuRBRlQNVggS/gA8R8gfsEAsREEFID4CANCQwkDJBHCQQQQH2SABMAdIN4KxFMYEBpAuBGuGgmAIhGWlEG0BBALADEHAyS5jzwAAK0nQH++DALNAAAAAElFTkSuQmCC>

[image5]: <data:image/png;base64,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>