# Part 3 — Technology Stack & Project Structure



Technology Stack

ReconX is designed as a modern, modular application with a clear separation between the user interface, backend services, data storage, and reconnaissance tool execution.

---

Frontend

Framework

- React
- Vite

Language

- TypeScript

UI

- Tailwind CSS

Recommended Libraries

- React Router
- TanStack Query
- Zustand (state management)
- React Hook Form
- Zod (validation)
- Recharts (charts)
- Monaco Editor (configuration editing)
- Xterm.js (live terminal output)
- React Table (structured findings)
- Framer Motion (animations)

---

Backend

Framework

- FastAPI

Language

- Python

Responsibilities

- API endpoints
- Authentication (future)
- Tool orchestration
- Background jobs
- Result parsing
- AI integration
- Report generation
- Project management

---

Database

Recommended primary database:

- PostgreSQL

Alternative for local/offline deployments:

- SQLite

Store:

- Projects
- Targets
- Scan history
- Jobs
- Findings
- Reports
- Tool metadata
- User settings
- AI summaries
- Logs

---

Cache & Messaging

Recommended:

- Redis

Uses:

- Job queue
- Session cache
- Progress updates
- Background workers
- Temporary scan state

---

Background Workers

Recommended options:

- Celery
- RQ
- Dramatiq

Responsibilities:

- Execute long-running scans
- Run multiple jobs concurrently
- Retry failed tasks
- Stream progress to the frontend

---

API Communication

Primary:

- REST API

Real-time updates:

- WebSockets

Used for:

- Live terminal output
- Scan progress
- Job status
- Notifications
- AI completion events

---

AI Integration

Designed to support multiple providers through an abstraction layer.

Potential providers:

- OpenAI
- Local LLMs
- Ollama
- Future enterprise AI integrations

AI should assist with interpretation and prioritization, not replace the underlying reconnaissance tools.

---

Report Generation

Supported formats:

- HTML
- Markdown
- PDF
- JSON
- CSV

Reports should combine:

- Executive summaries
- Technical findings
- Evidence
- Risk ratings
- AI-generated observations (when enabled)

---

Directory Structure (Conceptual)

ReconX/
├── backend/
│   ├── api/
│   ├── core/
│   ├── models/
│   ├── services/
│   ├── parsers/
│   ├── workers/
│   ├── integrations/
│   ├── reports/
│   ├── ai/
│   └── database/
│
├── frontend/
│   ├── components/
│   ├── pages/
│   ├── layouts/
│   ├── hooks/
│   ├── services/
│   ├── stores/
│   ├── assets/
│   └── utils/
│
├── tools/
│
├── plugins/
│
├── reports/
│
├── scans/
│
├── logs/
│
├── exports/
│
├── config/
│
└── docs/

---

Tool Integration Philosophy

Each integrated tool should have:

- Dedicated adapter
- GUI configuration page
- Input validation
- Live terminal output
- Structured parser
- Error handling
- Progress updates
- History support
- Export compatibility
- AI analysis compatibility

Simply invoking a command-line tool is not considered a complete integration.

---

Configuration Management

Configuration should be centralized and include:

- Tool paths
- API keys
- Scan defaults
- Performance limits
- AI provider settings
- Report preferences
- Export options
- Logging configuration
- User interface preferences

---

Logging

Separate logs should be maintained for:

- Application events
- Scan execution
- Individual tools
- Worker processes
- API requests
- AI interactions
- Error traces

This simplifies troubleshooting and auditing.

---

Cross-Platform Goals

ReconX should primarily target Linux environments, while maintaining compatibility where possible with:

- Windows
- macOS

Tool availability may vary by operating system, so adapters should detect missing dependencies and provide clear guidance.

---

Deployment Options

Planned deployment models include:

- Local desktop installation
- Developer environment
- Docker-based deployment
- Virtual machine deployment
- Future server and enterprise deployments

---

Design Principles Recap

Throughout development, the following principles should remain consistent:

- Modular architecture
- Clear separation of concerns
- Consistent user experience
- Safe execution of external tools
- Extensible plugin system
- Structured data over raw output
- Real-time feedback during scans
- Professional reporting
- Maintainability and scalability

This technology stack provides a solid foundation for the remaining sections of the ReconX Knowledge Base, which will cover the detailed backend architecture, frontend architecture, database schema, APIs, reconnaissance modules, tool integrations, GUI specifications, AI features, and implementation roadmap.