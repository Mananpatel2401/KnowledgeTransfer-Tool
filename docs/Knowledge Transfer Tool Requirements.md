# **Software Requirements Specification: Intelligent Project Onboarding and Knowledge Transfer Platform**

## **Executive Summary and Market Context**

Corporate knowledge fragmentation represents a major hurdle for engineering teams, particularly during employee onboarding and cross-project transitions.1 Critical institutional knowledge is typically split across video meeting recordings, unstructured document repositories, and scattered wiki pages.1 The average knowledge worker spends approximately 20% of their productive time searching for internal information, creating a significant bottleneck for new hires trying to get up to speed.2

Traditional knowledge management systems rely heavily on manual curation, making them prone to outdated information and poor search performance.1 To resolve these inefficiencies, this specification outlines the requirements for an intelligent Knowledge Transfer (KT) platform.5 The system ingests, processes, and structures multi-modal enterprise data, converting passive organizational files into a secure, searchable, and interactive onboarding engine.5

The competitive landscape of enterprise knowledge management features several distinct approaches to handling corporate data:

| Platform Class | Core Mechanism | Technical Strengths | Architectural Gaps |
| :---- | :---- | :---- | :---- |
| **Verified Knowledge Repositories** (e.g., Guru) | Curated, human-verified, bite-sized knowledge cards.1 | High information accuracy, clear citations, and built-in review workflows.1 | Limited task automation; relies on ongoing manual curation.1 |
| **Universal Enterprise Search** (e.g., Glean) | Universal discovery across connected application stacks.1 | High scalability, real-time index updates, and robust permission management.1 | Focuses primarily on finding information rather than taking action on retrieved files.1 |
| **Organizational Context Graphs** (e.g., Coworker) | Contextual memory graphs mapping business entities, roles, and activities.1 | Supports complex, multi-step workflows with built-in human approval checks.1 | Requires deep, complex integration across the entire legacy system stack.1 |
| **Autonomous Action Engines** (e.g., Nexus) | Knowledge-driven autonomous agents interacting with enterprise systems.6 | Directly executes business transactions across database connections.6 | High development overhead and complex orchestration requirements.6 |

To maximize onboarding efficiency, the proposed KT platform combines automated ingestion, highly accurate speech-to-text processing, document layout preservation, and permission-aware semantic search.8 By integrating these components, the platform aims to replicate the onboarding efficiency gains observed in modern workspace AI systems, such as reducing average developer ramp-up times by up to 36 hours.5

## ---

**Multi-Platform Meeting Recording and Transcription Infrastructure**

### **Meeting Bot Orchestration**

To record project-specific standups, system design reviews, and architecture sessions across Zoom, Microsoft Teams, and Google Meet, the platform implements an API-driven virtual participant bot.8 This bot enters scheduled meetings automatically via a programmatic participant flow, removing the need for host permissions or manual user attendance.8

Meeting Scheduled (API/Calendar Trigger)  
               |  
               v  
  Platform Dispatches Bot (POST /start)  
               |  
               v  
Bot Joins Call (Zoom, Teams, Google Meet)  
               |  
               \+---\> Streams Live Media (WebSockets \- Mixed PCM/H.264)  
               |  
               \+---\> Fires Event Logs (Webhooks \- Joins, Leaves, Active Speaker)  
               |  
               v  
Meeting Concludes (bot.status\_change \-\> done)  
               |  
               v  
      Artifact Compilation & Storage

The system manages the bot lifecycle through an asynchronous pipeline, communicating with the core platform via real-time webhooks and secure WebSocket streams 13:

* **Initialization:** The platform triggers the bot by sending an HTTP POST request to the /start endpoint of the orchestration server, passing the target meeting URL and connection parameters.14  
* **Active Stream Management:** Once active in the call, the bot captures mixed audio and individual participant video feeds.13 Real-time media is streamed over secure WebSockets (wss://) utilizing mixed PCM for audio and H.264 or raw PNG sequences for video.14  
* **Telemetry and Webhook Event Handling:** While the meeting is running, the bot sends real-time webhook updates to the platform’s /wh endpoint.14 These events track participant changes, active speaker statuses, and meeting chat logs.14  
* **Artifact Retrieval:** When the meeting ends, the bot transitions to a completed state, firing a bot.status\_change webhook.14 The platform then retrieves short-lived, secure download URLs for the compiled high-fidelity audio and video recordings.13

The meeting bot's webhook integration is organized around several key event types and downstream processing actions:

| Webhook Event Type | Event Payload Attributes | Platform Processing Action |
| :---- | :---- | :---- |
| participant\_events.join / leave 14 | Participant email address, unique identifier, and timestamp.8 | Updates the meeting attendance log and maps speaker profiles.8 |
| participant\_events.speech\_on / off 14 | Speaker identifier and millisecond-level timestamps.14 | Feeds speaker timing data into the diarization engine.14 |
| transcript.data 14 | Raw text chunks, word-level timestamps, and speaker tags.14 | Streams real-time transcription data directly to the user interface.14 |
| bot.status\_change 14 | Status code (done or error) and artifact IDs.14 | Triggers the batch transcription, document parsing, and indexing pipeline.13 |

### **Speech-to-Text and Speaker Diarization Pipeline**

To handle the "note who is speaking and make summaries accordingly" requirement, the platform processes captured audio through a transcription pipeline.17 System transcription accuracy is measured using the Word Error Rate (![][image1]) metric:

![][image2]  
where ![][image3] represents substitutions, ![][image4] represents deletions, ![][image5] represents insertions, and ![][image6] represents the total number of words in the baseline reference text.18

To extract speaker turns and identify who is speaking, the pipeline runs acoustic speaker diarization.15 This analysis groups audio segments by speaker, matching acoustic profiles with participant metadata (such as names and email addresses) captured during the live meeting.8

Once the diarized transcript is compiled, the platform runs downstream text summarization.9 This step processes the transcript into thematic paragraphs, extracts key technical decisions, and isolates explicit action items assigned to specific team members.9

The speech-to-text pipeline can be configured to use various transcription engines, depending on the system's operational requirements:

| STT Engine Option | Cost Profile | Diarization & Analytics Capabilities | Deployment Flexibility | Best-Fit Scenarios |
| :---- | :---- | :---- | :---- | :---- |
| **OpenAI Whisper** | Low cost.16 | Basic batch transcription; lacks native real-time diarization.17 | Highly flexible; supports local GPU hosting or cloud API endpoints.16 | Multi-language projects requiring low-cost processing.17 |
| **AssemblyAI** | Moderate cost.9 | High-accuracy speaker diarization, PII redaction, and semantic chapter tagging.9 | Hosted cloud API with built-in SOC 2 Type II security compliance.18 | Complex business meetings requiring detailed, structured analysis.9 |
| **Deepgram** | Moderate cost.9 | Low-latency speaker diarization optimized for real-time streaming.9 | Support for both cloud services and on-premises container deployments.9 | Live transcription and real-time meeting annotations.17 |
| **Speechmatics** | High cost.15 | Integrated real-time and batch diarization included without extra fees.15 | Native support for cloud, local container, and edge device hosting.15 | Highly regulated deployments with strict data residency constraints.15 |

## ---

**Document Ingestion, Parsing, and Confluence Integration**

### **Document Loaders and Structure Preservation**

Standard Operating Procedures (SOPs) and project manuals are often stored in static formats like PDFs and text documents.3 To make this information searchable, the platform implements document-parsing engines (such as LangChain or LlamaIndex loaders).10

Standard text-extraction processes often discard document layout details, which can degrade search performance.10 To maintain context, the ingestion pipeline extracts document content in Markdown format, preserving structural elements like headings, lists, tables, and internal links.10

The ingestion layer handles diverse file formats using specialized extraction pipelines:

* **Portable Document Format (PDF):** Parsed using OCR-enabled layout engines to extract body copy, code blocks, and schematic tables.5  
* **Microsoft Word & Excel (.docx, .xlsx):** Decoded to preserve tabular relationships, metadata attributes, and cell alignments.5  
* **Raster Images (.png, .jpeg):** Processed through vision-language models to generate descriptive textual descriptions.10

Any attachments embedded within these source documents are extracted as plain text and linked directly to their parent file.10

### **Confluence Synchronization Mechanics**

Confluence spaces serve as dynamic, evolving document repositories.3 To keep the platform's knowledge base current without constantly rebuilding the vector database—which can waste API tokens and computing power—the platform integrates a synchronization pipeline using orchestrators like Apache Airflow or Flink SQL.7

The platform connects to Confluence using two main authentication methods 10:

1. **Personal Access Tokens (PAT):** Used primarily for on-premises Confluence Data Center installations, running under the specific permissions of the user who generated the token.10  
2. **Username and API Token (OAuth2):** Used primarily for Atlassian Cloud instances to authenticate and authorize the data integration pipeline.10

To maintain an up-to-date knowledge base, the system evaluates and runs two primary synchronization strategies:

| Sync Strategy Attribute | Auxiliary Database Tracking Strategy | Newest-to-Oldest Traversal Strategy |
| :---- | :---- | :---- |
| **Operational Mechanism** | Tracks pages using an internal database table containing the page ID, version number, and last-updated timestamp.10 | Iterates through pages sorted by latest modification, comparing live hashes with stored vector metadata.10 |
| **API Call Overhead** | Low; only modified pages are fetched after the initial timestamp check.10 | High; requires crawling and verifying hashes for each page in the space hierarchy.10 |
| **Database Requirements** | Requires maintaining an auxiliary relational tracking table.10 | Does not require an auxiliary tracking table; relies on vector database metadata.10 |
| **Primary Use Case** | Best for large, highly active spaces with frequent daily updates.10 | Best for smaller, more stable spaces with infrequent document changes.10 |

## ---

**Permission-Aware Retrieval-Augmented Generation**

### **The Core Threat of Retrieval Leakage**

In enterprise settings, different documents carry varying levels of sensitivity and access permissions.21 Standard Retrieval-Augmented Generation (RAG) implementations assume a uniform access model, where all retrieved content is equally accessible to any user.21

In a multi-project organization, this can lead to Retrieval Data Leakage, where an unauthorized user (such as a contractor or a new hire on a different project) can access sensitive files through general search queries.21 To mitigate this risk, the platform implements a Zero Trust permission-aware RAG pipeline.21

User Query \+ Identity SIDs  
             |  
             v  
\+------------------------------------------------------+  
| Vector Database Pre-Filter Expression                |  
|                                                      |  
|  Expression: (allowed\_sids CONTAINS user\_sid) AND     |  
|              (denied\_sids NOT CONTAINS user\_sid)     |  
\+--------------------------+---------------------------+  
                           |  
                           v \[Limits search to authorized subset\]  
              
                           |  
                           v  
               Authorized Vector Chunks

### **Metadata Security Tagging at Ingestion**

Security controls are applied during the ingestion phase.11 When a document or meeting transcript is parsed, the ingestion pipeline reads its native permissions.11 For files imported from Windows file shares, this is done by reading the file's Discretionary Access Control List (DACL).11 For Confluence content, page-level permissions are retrieved directly via the Confluence API.3

These permissions are parsed into two normalized, lowercased arrays of security identifiers (SIDs) 11:

* allowed\_sids: Accounts, groups, or roles granted explicit read permissions.11  
* denied\_sids: Accounts, groups, or roles explicitly blocked from access.11

These arrays are saved as metadata attributes alongside the vector embeddings in the database (such as Milvus, Qdrant, or Zilliz Cloud) 3:

Python

from pymilvus import Collection, schema

fields \=

Every chunk extracted from a parent document inherits these identical security identifiers, matching native file-system security behavior.11

### **Real-Time Pre-Filtering and Search Mechanics**

When a user queries the platform, the system resolves their identity to their specific security identifiers (![][image7]).11 Rather than filtering search results after the vector search is complete—which can lead to empty result sets if unauthorized documents dominate the top matches—the database applies the permission filter *before* performing the vector search.11

For a user with active identifiers ![][image8], the vector database executes an Approximate Nearest Neighbor (ANN) search, constrained by the following pre-filter condition 11:

![][image9]  
This ensures the vector search engine only evaluates document chunks the user is authorized to view, completely preventing unauthorized data from entering the retrieval pipeline.11

To measure semantic similarity within this authorized vector space, the system calculates the Cosine Similarity between the query vector ![][image10] and the document chunk vector ![][image11] 3:

![][image12]  
To illustrate this mechanism in practice, the following table details how the database evaluates visibility for different user profiles based on a document's security metadata:

| Document ID | Source Document | Metadata Tag: allowed\_sids | Metadata Tag: denied\_sids | User Authorization Profile | Access Retrieval Result |
| :---- | :---- | :---- | :---- | :---- | :---- |
| chk\_hr\_20 24 | Employee Compensation.24 | \["group\_hr\_admin", "role\_exec"\].22 | \["group\_interns"\].11 | **User 1:** \["group\_interns", "role\_engineer"\].11 | **Blocked:** User matches an explicit deny group.11 |
| chk\_hr\_20 24 | Employee Compensation.24 | \["group\_hr\_admin", "role\_exec"\].22 | \["group\_interns"\].11 | **User 2:** \["group\_hr\_admin"\].22 | **Allowed:** User matches an allowed group and is not denied.11 |
| chk\_dev\_81 22 | Auth Deployment SOP.22 | \["group\_engineering\_leads", "group\_developers"\].22 | \`\` | **User 3:** \["group\_marketing"\] | **Blocked:** User does not match any allowed security identifiers.11 |

To maintain strict security boundaries, the retrieved chunks must remain isolated during the ranking phase.24 Reranking models (such as BAAI/bge-reranker-large) are placed behind the database filter, processing only authorized text chunks.24 This prevents unauthorized metadata from leaking into system logs or traces.24

For database-backed agent workflows, the platform implements SQL Row-Level Security (RLS) to enforce tenant isolation at the database layer 24:

SQL

ALTER TABLE organization\_knowledge ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant\_isolation\_policy ON organization\_knowledge  
    USING (tenant\_id \= current\_setting('app.current\_tenant\_id'));

## ---

**Enterprise Security, Regulatory Compliance, and Data Minimization**

To deploy the platform within regulated sectors, the system must adhere to strict enterprise compliance frameworks, including SOC 2 Type II, GDPR, and localized data residency laws.25 While standard SaaS evaluations focus on vendor policy audits, AI-driven platforms require technical controls to mitigate the risks of data leakage and secondary model training.26

User App Request (Prompt \+ Context)  
       |  
       v (In-Memory Processing Only)  
\+--------------------------------------------+  
|  Stateless Pass-Through Proxy              |  
|                                            |  
|  \- Dynamic Schema Mapping (JSONata)        |  
|  \- Ephemeral Memory Buffers                |  
|  \- Zero Disk-Caching Policy                |  
\+---------------------+----------------------+  
                      |  
                      v (Encrypted Transit via TLS)  
\+--------------------------------------------+  
|  ZDR-Enforced LLM Endpoint                 |  
|  (e.g., Azure OpenAI / Anthropic Enterprise)|  
|                                            |  
|  \- Zero Persistent Storage / Logging       |  
|  \- No Secondary Model Training             |  
\+--------------------------------------------+

### **Zero Data Retention Architecture**

To prevent the storage or exposure of sensitive data processed by third-party Large Language Models (LLMs), the platform implements a Zero Data Retention (ZDR) architecture.25 Under standard configurations, AI API providers retain prompts and completions for up to 30 days to monitor for abuse.26

To eliminate this data-at-rest risk, the platform routes all LLM calls through dedicated, ZDR-compliant enterprise endpoints (such as Azure OpenAI or Anthropic Enterprise APIs).26 These endpoints guarantee that:

1. Inputs and outputs are processed strictly in-memory and are never written to disk, persistent logs, or diagnostic caches.26  
2. Customer prompts and generated responses are never used to train, fine-tune, or validate public or proprietary models.26  
3. Data is processed entirely within designated geographic regions to satisfy regional data residency requirements.26

To support this design, the integration gateway operates as a stateless pass-through proxy.25 The proxy translates data schemas on the fly using declarative templates (like JSONata), holding payloads in ephemeral memory buffers and purging them the moment the HTTP response is completed.25

### **GDPR Compliance and the Right to Erasure**

To comply with GDPR mandates, the platform implements several core privacy controls 25:

* **Data Minimization (Article 5):** The RAG pipeline applies strict retrieval limits, sending only the minimum necessary text chunks to the LLM to satisfy the user's request, rather than exposing entire files.25  
* **Records of Processing Activities (Article 30):** The system maintains an immutable, metadata-only audit log that records processing events (e.g., sync cycles, user queries, and LLM calls) without storing any of the underlying text or PII.25  
* **The Right to Erasure (Article 17):** When a user or data subject requests data deletion, the platform initiates an automated deletion cascade.27

This process purges the corresponding documents, text chunks, and cached embeddings from the vector database, updating the synchronization index to prevent the data from being re-ingested.10

## ---

**Onboarding-Specific Functional Requirements**

The primary objective of the platform is to streamline the onboarding process for new employees joining a project.4 By centralizing scattered information, the system reduces the time new hires spend searching for context and decreases their reliance on senior engineers.1

To address these onboarding challenges, the platform implements several user-facing features:

                      New Hire Query Submitted  
                                 |  
                                 v  
            User Identity (SIDs) and Role Resolved  
                                 |  
                                 v  
        Pre-Filtered Vector Search Execution (Qdrant/Milvus)  
                                 |  
                                 \+---\> Matches Diarized Meeting Transcripts  
                                 |  
                                 \+---\> Matches Confluence SOP Sections  
                                 |  
                                 \+---\> Matches Local Project PDFs  
                                 |  
                                 v  
              Context Synthesis and Reranking (CrossEncoder)  
                                 |  
                                 v  
      ZDR-Compliant LLM Answer Generation (with Citations)

* **Interactive Project Q\&A:** New hires can ask natural language questions about the project (e.g., "How do I configure my local development environment for the authentication service?" or "What architectural decisions were made during last week's backend standup?").2  
* **Context-Aware Synthesized Answers:** The system queries the pre-filtered vector database, retrieves relevant text chunks from meeting transcripts, Confluence pages, and local PDFs, and synthesizes a comprehensive response.1  
* **Traceable Citations:** Every generated response includes clear, inline citations linking directly to the source documents, specific meeting recording timestamps, or Confluence pages.1 This transparency helps users verify the accuracy of the information and locate the original files for further context.1  
* **Onboarding Path Generation:** Using the project's historical data, the platform can generate a structured onboarding path for new hires.4 This roadmap organizes key meetings, setup guides, and architectural overviews into a step-by-step checklist, helping developers ramp up more efficiently.4

## ---

**Implementation Recommendations and Strategic Roadmap**

Deploying the platform successfully requires a structured, phase-based implementation approach that balances technical development with organizational adoption:

### **Phase 1: Ingestion Infrastructure and Foundational Pipelines**

* Set up the virtual meeting bot integration to record standups and design reviews across Zoom, Microsoft Teams, and Google Meet.8  
* Configure the diarization and speech-to-text pipeline to process audio files and generate speaker-labeled transcripts.9  
* Connect the document-parsing pipeline to extract content from PDFs and SOPs, converting files into Markdown format to preserve layout structure.10

### **Phase 2: Knowledge Base Synchronization and Permission Modeling**

* Integrate the Confluence connector, using Personal Access Tokens (PAT) or OAuth2 depending on the organization's hosting environment.10  
* Implement an incremental synchronization workflow to track document changes, keeping the vector database up to date without redundant processing.10  
* Map active user directory groups and file permissions to create security identifier (SID) metadata arrays for each document chunk.11

### **Phase 3: Secure Retrieval and Compliance Engineering**

* Configure pre-filtering rules in the vector database to enforce access controls during semantic search, ensuring users only retrieve authorized information.11  
* Set up a stateless, pass-through proxy to manage all communication with third-party language models.25  
* Route all synthesized query packages to enterprise, Zero Data Retention (ZDR) endpoints to maintain compliance with SOC 2 Type II and GDPR standards.26

### **Phase 4: User Interface Deployment and Onboarding Playbooks**

* Launch the user portal, exposing the interactive Q\&A interface, citation links, and automated onboarding checklists.1  
* Establish monitoring and auditing workflows to log system interactions and handle right-to-erasure deletion requests in compliance with regulatory standards.27

#### **Works cited**

1. Guru vs Glean: Which AI Knowledge Management Tool is Better? \- Coworker AI, accessed on May 17, 2026, [https://coworker.ai/blog/guru-vs-glean](https://coworker.ai/blog/guru-vs-glean)  
2. Glean AI: A Comprehensive Guide \- Guru, accessed on May 17, 2026, [https://www.getguru.com/reference/what-is-glean-ai](https://www.getguru.com/reference/what-is-glean-ai)  
3. Building AI Apps with Confluence Data: Vector Search for Smarter Insights \- Zilliz, accessed on May 17, 2026, [https://zilliz.com/data-connectors/zilliz-fivetran-confluence](https://zilliz.com/data-connectors/zilliz-fivetran-confluence)  
4. Work AI for knowledge management \- Glean, accessed on May 17, 2026, [https://www.glean.com/solutions/knowledge-management](https://www.glean.com/solutions/knowledge-management)  
5. Glean – Work AI that Works | Agents, Assistant & Search, accessed on May 17, 2026, [https://www.glean.com/](https://www.glean.com/)  
6. Top 10 AI Tools for Enterprise Knowledge Management (2026) | Nexus, accessed on May 17, 2026, [https://agent.nexus/blog/top-10-ai-tools-enterprise-knowledge-management](https://agent.nexus/blog/top-10-ai-tools-enterprise-knowledge-management)  
7. Confluence Q\&A Bot using Retrieval Augmented Generation (RAG ..., accessed on May 17, 2026, [https://medium.com/@cybergavin/confluence-q-a-bot-using-retrieval-augmented-generation-rag-bc8434ef7e3f](https://medium.com/@cybergavin/confluence-q-a-bot-using-retrieval-augmented-generation-rag-bc8434ef7e3f)  
8. Zoom Transcription API \- Recall.ai, accessed on May 17, 2026, [https://www.recall.ai/product/zoom-transcription-api](https://www.recall.ai/product/zoom-transcription-api)  
9. AssemblyAI vs Deepgram: Best Speech-to-Text API \[2026\] \- Gladia, accessed on May 17, 2026, [https://www.gladia.io/blog/assemblyai-vs-deepgram](https://www.gladia.io/blog/assemblyai-vs-deepgram)  
10. An easy guide for integrating Confluence in RAG applications ..., accessed on May 17, 2026, [https://www.arionkoder.com/insights/an-easy-guide-for-integrating-confluence-in-rag-applications](https://www.arionkoder.com/insights/an-easy-guide-for-integrating-confluence-in-rag-applications)  
11. Item-Level Permissions in RAG: Why Your Vector Database Needs Access Control, accessed on May 17, 2026, [https://kirkryan.co.uk/item-level-permissions-in-rag-why-your-vector-database-needs-access-control/](https://kirkryan.co.uk/item-level-permissions-in-rag-why-your-vector-database-needs-access-control/)  
12. How to build a meeting bot \- Recall.ai, accessed on May 17, 2026, [https://www.recall.ai/blog/how-to-build-a-meeting-bot](https://www.recall.ai/blog/how-to-build-a-meeting-bot)  
13. Google Meet Bot API \- Recall.ai, accessed on May 17, 2026, [https://www.recall.ai/product/meeting-bot-api/google-meet](https://www.recall.ai/product/meeting-bot-api/google-meet)  
14. recallai/meeting-bot: Build a cross-platform meeting bot that ... \- GitHub, accessed on May 17, 2026, [https://github.com/recallai/meeting-bot](https://github.com/recallai/meeting-bot)  
15. Best speech-to-text AI guide: APIs, platforms and services compared \- Speechmatics, accessed on May 17, 2026, [https://www.speechmatics.com/company/articles-and-news/best-speech-to-text-ai-guide-apis-platforms-and-services-compared](https://www.speechmatics.com/company/articles-and-news/best-speech-to-text-ai-guide-apis-platforms-and-services-compared)  
16. Cheapest Audio Transcription APIs in 2025: Whisper via API vs AssemblyAI vs Deepgram, accessed on May 17, 2026, [https://dev.to/fredpsantos33/cheapest-audio-transcription-apis-in-2025-whisper-via-api-vs-assemblyai-vs-deepgram-2f2a](https://dev.to/fredpsantos33/cheapest-audio-transcription-apis-in-2025-whisper-via-api-vs-assemblyai-vs-deepgram-2f2a)  
17. Whisper vs. AssemblyAI vs. Deepgram (2026): Which Transcription API Should You Pick?, accessed on May 17, 2026, [https://vidnavigator.com/en/blog/whisper-vs-assemblyai-vs-deepgram](https://vidnavigator.com/en/blog/whisper-vs-assemblyai-vs-deepgram)  
18. Top OpenAI Whisper Alternatives for Speech-to-Text \- AssemblyAI, accessed on May 17, 2026, [https://www.assemblyai.com/blog/whisper-alternatives](https://www.assemblyai.com/blog/whisper-alternatives)  
19. Building a RAG System connected to Confluence using Airflow, FastAPI and Qdrant \- GitHub, accessed on May 17, 2026, [https://github.com/MauriceKuenicke/Confluence-RAG](https://github.com/MauriceKuenicke/Confluence-RAG)  
20. How to implement vector search-based RAG with Flink SQL in Confluent Cloud, accessed on May 17, 2026, [https://developer.confluent.io/confluent-tutorials/gen-ai-vector-search/flinksql/](https://developer.confluent.io/confluent-tutorials/gen-ai-vector-search/flinksql/)  
21. Permission-Aware RAG: Identity and Access Management (IAM)-Based Access Filtering in Multi-Resource Environments \- ResearchGate, accessed on May 17, 2026, [https://www.researchgate.net/publication/397278007\_Permission-Aware\_RAG\_Identity\_and\_Access\_Management\_IAM-Based\_Access\_Filtering\_in\_Multi-Resource\_Environments](https://www.researchgate.net/publication/397278007_Permission-Aware_RAG_Identity_and_Access_Management_IAM-Based_Access_Filtering_in_Multi-Resource_Environments)  
22. Mastering RAG Chatbot Security: ACL and Metadata Filtering with ..., accessed on May 17, 2026, [https://community.databricks.com/t5/technical-blog/mastering-rag-chatbot-security-acl-and-metadata-filtering-with/ba-p/101946](https://community.databricks.com/t5/technical-blog/mastering-rag-chatbot-security-acl-and-metadata-filtering-with/ba-p/101946)  
23. Permission-Aware RAG: Identity and Access Management (IAM)-Based Access Filtering in Multi-Resource Environments \- IEEE Xplore, accessed on May 17, 2026, [https://ieeexplore.ieee.org/iel8/6287639/10820123/11224764.pdf](https://ieeexplore.ieee.org/iel8/6287639/10820123/11224764.pdf)  
24. Secure RAG: Authorisation-Aware Retrieval and Row-Level Security | by Satyam Yadav, accessed on May 17, 2026, [https://photokheecher.medium.com/secure-rag-authorisation-aware-retrieval-and-row-level-security-c6542500ec21](https://photokheecher.medium.com/secure-rag-authorisation-aware-retrieval-and-row-level-security-c6542500ec21)  
25. Zero Data Retention MCP Servers: Building SOC 2 & GDPR Compliant AI Agents \- Truto, accessed on May 17, 2026, [https://truto.one/blog/zero-data-retention-mcp-servers-building-soc-2-gdpr-compliant-ai-agents/](https://truto.one/blog/zero-data-retention-mcp-servers-building-soc-2-gdpr-compliant-ai-agents/)  
26. What is zero data retention AI? \- Decagon, accessed on May 17, 2026, [https://decagon.ai/glossary/what-is-zero-data-retention-ai](https://decagon.ai/glossary/what-is-zero-data-retention-ai)  
27. AI Agent Security & Compliance: SOC 2, GDPR, and Key Risks \- Voiceflow, accessed on May 17, 2026, [https://www.voiceflow.com/blog/ai-agent-builder-security-compliance-enterprise-guide](https://www.voiceflow.com/blog/ai-agent-builder-security-compliance-enterprise-guide)  
28. Zero Data Retention Enforcement for AI Agents: The New Standard for Enterprise Trust, accessed on May 17, 2026, [https://neuraltrust.ai/blog/zero-data-retention-agents](https://neuraltrust.ai/blog/zero-data-retention-agents)  
29. Zero Data Retention for Responsible AI \- Agentech, accessed on May 17, 2026, [https://www.agentech.com/how-it-works/security](https://www.agentech.com/how-it-works/security)

[image1]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADIAAAAYCAYAAAC4CK7hAAADAUlEQVR4Xu2WWahOURTHl3l6EMmQIeQBUeYhyVBKHgwPCOGJMr0Qoei+iCfywIPQzRDhwZQhmTJEHoSU+V5DhsiUITL9/99a+9511/fdz/fiQZ1//Wqf9d/rnLP32XvtI5IpU6ZSdAtUgvvgEagAXUAzcNuuk3cTNMllicwDT0RzyXaLex0C90rgQkow7QFPwUujUvQ9yHmwDDROnb3Wgt9gBagTvP3mzQf1gjcZPAD9JT+PYv+RovlnRSehgehLNAf9wGVw3fp7dRfNO+FinNwJ4B246uJVWiiaxJFGbRL1pkVD1Bsag0GcAOYvj4ZpPDgYg9As0bwl0YD2inqjozHdjHUh3gZ8NG9B8HqC8hArpH2i+YNdrD3oYO1hYKPzkraK5vGrRXF50ZsRjbFmbAlxXm8zb1XwDkj1yxTTK9HJqO9i68EIa/cB45yXxH3JJVQ3xDuDH+CG5C91GST6stwPSXwABzHFvA3O48DL3HVt4ldjLjdzR9AbzBUdWCPXL4pfjHksFl5c3s9E902n4OXUTTTxtIsdBu3AGPPKLc6ZPQma2nUxpf1xF1wU3dTfRDd+MXHJMO8OOCL6Xs/BezDR9ctTS9HEVD3YeaW1B5jHgVEsDDOt/Telisd7JJWB1e66rWsnpf3BVZHUF3wGm10sT1yHv0TPhYbglFTX6a6iN+WMtgDHpXCpjWKf1+CD1FzLLPFDrM1nXZL8fcCSXmh/XAFfREt4rXoLPoHFYKqL8+U5EB6OrC6sMqWol2je0Wg4zREdmBfXvl8BSZwYDo4T7gtHnh6K3uBYiPMGP0VnYnfwimmR6P2WRsPE0s4V0DrEZ4vmxfODhYJx7pOiuiY6WlawqDfgq2jpK1XcpHywPz8oLotJ4AXYGTyKvyfMGxjioyzOPIoDK3T+5CrRjhg0sXqsicFaxA3O/yM+lLBdYfD/iV+WX/i71CwCu8Bj0QkjPH/86uCePSeayyV5BvRwfpWGi1avQuK5UUq5/ddiceAvEX9fWgUvU6ZMmf4T/QHuv73ZrDx0lQAAAABJRU5ErkJggg==>

[image2]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAmwAAAAsCAYAAADYUuRgAAADvklEQVR4Xu3dW8ilUxgH8OVUDuV4MaEkSSKFSORCDZIbFMkF5UJKXCkZOV2MKEUSF6TkWLiQnAufElESUiaEYgY3JOecnsd69+w169vb/saM9rTn96t/ex3e3u+7fHrXetdbCgAAAAAAAAAAAAAAAAAAAAAAAAAAAADwvzsysvfQPrCdAABgvk6ObBjau0XWRfYaT2+RvyJXD+1zI29FVo+nt8iOkW8j+/YTAACLZn3kiqa/tmlP8mg/8C+yYDum6e8R+aTpT3JiPzBFPhHM+wMALLwsep5r+rOWQ5f6gSnyPk/2g2V2kXVaPzDF42X2vQAAFsKpkS9KLX6+LLMLtlf7gSnujRzdD5bZRdbp/cAUeZ9n+kEAgEW1U+TaUougW7q5dECTN7r+Ps11rY9L3WfWOizyaTeW9i/j+13QtDP5v02S/+tV/SAAwKJ5r+v/ErmyG+ut9Alb/yRtVeSbyC7deG+lT9i+L9OLOQCAhfF71/8tcng31vuvBduLkc+7sUlWUrAdEXm+HwQAWES5/PlZqfvNZr29OTKrYHu/1OM2/ii1QMs8UpYvj04zq2C7NfJjqX9j0vIqAMAyN0fWNP18e/GysulyXe7n2qHp59wpkVdKXSLcNXJs5J3mmnzSNXpKlcdhnBV5czw9N2f3A1tZ7lsDANiqLi+bbn6/q9SN861JZ4tlUTc6VHakPQbjorJ8WbHvAwCwAmdE7mn690Wua/pPNO3W15Gdh/Ztw++Zw2/6qNRlv5GDI+82fQAAVujQyEtD+6lSD369f+i/ENl9aLfy6Vo+LXst8mupS6O9nP+w1Ht/V6YvRea9cl/ZKEtDXo7cvvEqAIDtWH7LMveeZUF1TeS4Ugu3dOHook57Sv+NkevHUxvl/Ojg2dxkf3czBwDAZvohcv7QzoNkP4jcMZ5eJouxp7uxS5r2QWVc9KVcGv2z6bcOKfWp3qQc31wHALBd64upn0vdczZNFmwnDO18S/ScyIPj6X8+sN4WW3n9hshRzRgAAJvhga5/U9dvfVVqAZa/eY7YT6WeWZZLqemhUgu+fCnh2WFsabgm96UBAMAW2TOyrtSCNM+XG8kDdPPN19ebMQAA5ijfbL246a8utYhrDxAGAGCOsjDLpd+Thv7ayHnjaQAA5unS4Xd9qR+UT28PvwAAbAPyLdd0QxmfN3fn8AsAwJzlR+sfa/oPl3pG3X7NGAAAc5RfcejPi/PRegCAbUh+lWFVN6ZgAwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAALZRfwNzWpqzpXnRgAAAAABJRU5ErkJggg==>

[image3]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAA0AAAAYCAYAAAAh8HdUAAABAklEQVR4Xu3SP0tCcRTG8ZOKFSW4Ce5NEoENEeHSFAWNtQXh1NDg4htwNIiIegUu7W3SFrSEtjRJtAYNjrlUfg/ncu/vHm1zCXzgw4XzR+VcRf5tFlBDFUtRrYzleMKljgdc4x4fOMYAhWAuThNPKAa1NfzgOajFqeAb675BHnHhixr9ll+s+obYTz3wRc2N2FILGdcLD5LKodiS+sQdTrEYDvnomRv4kmRZdZEL5qZmBfu4xEhscS81EWXDF6KciS3pM5WS2Muclm2xpU3fOMIbsr5BrvAuk9eUW7FPO3H1HQzFzj2RHs7xij7a6OBF/jiAZit65sX+2fpudpP2PLPLGJWFLMbXxFTsAAAAAElFTkSuQmCC>

[image4]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABEAAAAXCAYAAADtNKTnAAAA70lEQVR4Xu2Suw5BQRCGx61To1BQaRUkavEWepWCpxCN6EWhU6LVewKd+yUuiaChUOAfc87JZtwegC/5mv0ns7uzS/TnG0k4gGu4gSs4gSM4hX1YgkGr/iNNeIMpY80Pi3BB0jRsZC8ZwwN06wCkSTZo6MCEd+Citg4sPHALL9CrMocsSZOCDgx6JDURte5QIymI68BgR1IT0oENv86eXs+D4ZfhBifoUtkDex4tHRjk6Mtg6/T5Khl4hRUdmPDHeneVKFzCLvSpzCFGcoqOWg/APDzCMskTP8G/ckgyKG5yhnOSbz6zrMKEVf/n97gDdUU146lezDIAAAAASUVORK5CYII=>

[image5]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAoAAAAYCAYAAADDLGwtAAAAjElEQVR4XmNgGHogAogfAPFjKH0PiG8DcRRCCSrYBMT/gdgDXQIZMALxKyD+DMSsaHIoQJsBYto2dAl0kM0AUViKLoEOVjNAFJqiSyADmPs+ATEzmhwKINl9ZegS6ADmPjN0CXTwkgESfizoEsjAiAFi2m50CRgIZYDE5wcg/sYAMfEhECcgqRkF+AEA8SAfH8Q2reIAAAAASUVORK5CYII=>

[image6]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABIAAAAYCAYAAAD3Va0xAAABF0lEQVR4Xu2TvUoDQRRGr1qZSkTSpBQMolUewML4ABKxtE2CtY2dYGMVEGysbAJJfAlBCwVFJIE0gRDSaKeNpBA1Z5wZdufuprDfA4edud8wf8uIZPyXbRziK75hM4z/eMQRDsSObQSpoo0f+IOrKlvAE7zFQhgl6eIR/kr6ime4r4uaIl7jEn7iO+aCESJ3mFe1BDU8dO1LsbuqRrEs4nOsP5MWrrv2ptiJzFE9ZbyI9Wfyovo3Yifbcv1T3IvidPz9xKmIncjXzf2sRHE6dYnux2N+9xi/cA2fwjidDm7oIhyL3dU9nqsswRz23VdjjjIRO9muyhIcYA/ndeC4wm9c1oFnR+y7MisazdMwb05TwgddzMiAKe70NCZlORKSAAAAAElFTkSuQmCC>

[image7]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACsAAAAYCAYAAABjswTDAAACKUlEQVR4Xu2WTYhNYRjH/4yP8VXGsFAYpUkYKYSF0KSmrCzsGIZsMKFmisLGaCZJrCwoC1aSRik1C1yZWShGFmwUC5KvmRpp1Czw//c8d857X27Xzb3XXZxf/brveZ63c5/znPc95wApKSllZQsdoZ/pR/cTHaKZ8VnAXjrsOc3RfFlRZtG1sGJ+uk88tiyYN9djp2AXp/GaIF9RNiAp9n6UC9kJ6/p/JS22XITFPohyIVVXbCY3lcMuVEGx65EU+zDKhexG8cW20KY4SObTPvoiThRiHZJiH0W5kDYU/3y9BGvGn9hPb8XBQtTR70ies/nooYNx8B+4Tg/Hwb/hGqzYH3RVlBMNdJSeiRPOJnqMHvLj6bSLto7PMBbSbthmfYfc/2qkR+hpOi2I/8Zi+hRW8ADdTufA3mQqQB1/Tmf6/JDN9JyPn9F5tIMuoR+yk8g22kun0j2w9T/BczrvPT++QHd4PC9T6Fn6ko4hWcff6Hlan0zN4QB9TU/SlR7TK7kddquFOvUe9j0i9tHbPhbL6Vd6kTbTiUGuIJPpUroAydXnQ13RRb6CdS6L7sZWH2+E7Qt1VWjZHfWxUHEHaT9seWgZlRzt6Ls+1sfNHR+rU29hm1dFaG1qiQgVooJW0+N0Bf1Ca9w3/lty9By9SjthXV3kcW3Ix/QErPO6O5dhu1+xG/QKrGDdPT3CtDduws5ZNibR2XGQzIgDsE5nqQ3Guhh9iqZUlF/2m3S1hbxBPgAAAABJRU5ErkJggg==>

[image8]: <data:image/png;base64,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>

[image9]: <data:image/png;base64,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>

[image10]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAwAAAAYCAYAAADOMhxqAAAAx0lEQVR4XmNgGAXDAugCcQ4QlwGxClSMFYhrgFgKpggEBIB4LRD/B+LHQDwbiM8C8Rwg7oWKm8BVA8FCqOBXBlSTVkDFUTQIIQnuhwlCAchZGBoskQRbYYJQIIckB9egjSQ4CSYIBVg1gELhA1TwCEwQCgyh4igaQCAeKvgXiDOhYnpAfBcqjqEBBPyB+CoDRNMrIL4MxF0MeDTAACcQc0HZ1gxEaEAGJGlwBeJ5DAgNoNh3RFGBBqKAeAEQz4ViEDsMSZ5GAACPuTqBdDC1/QAAAABJRU5ErkJggg==>

[image11]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAwAAAAZCAYAAAAFbs/PAAAA1UlEQVR4XmNgGP6AEYi5gVgciNnQ5DBAJhD/A+L/UGyCKo0JxBggmojWAAIKDCRqkGMgoEEUiHOBOAWIlRnwaACFwDwg/gHE14G4HYhXAvFTBhwaSqGCl4CYGUk8HCpOmQYhIP4EFQQ5BRlYQ8VB2BQmaIskWAYThAKsGhSRBEFOQwbIGsyQJV5BBfuRBRlQNVggS/gA8R8gfsEAsREEFID4CANCQwkDJBHCQQQQH2SABMAdIN4KxFMYEBpAuBGuGgmAIhGWlEG0BBALADEHAyS5jzwAAK0nQH++DALNAAAAAElFTkSuQmCC>

[image12]: <data:image/png;base64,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>