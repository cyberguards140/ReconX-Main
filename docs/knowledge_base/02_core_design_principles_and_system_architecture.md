# Part 2 — Core Design Principles & System Architecture



Design Philosophy

ReconX follows an orchestrator architecture, not a scanner architecture.

Its responsibility is to:

- Execute reconnaissance tools.
- Manage scan jobs.
- Collect raw outputs.
- Normalize findings.
- Correlate data from multiple sources.
- Store results centrally.
- Present information through a modern GUI.
- Generate reports.
- Provide AI-assisted analysis.

The actual reconnaissance is performed by proven open-source tools, while ReconX coordinates and enhances their output.

---

High-Level Architecture

                 User
                   │
                   ▼
        ┌────────────────────┐
        │  React/Vite GUI    │
        └────────────────────┘
                   │
          REST API / WebSocket
                   │
                   ▼
        ┌────────────────────┐
        │ FastAPI Backend    │
        └────────────────────┘
          │       │        │
          │       │        │
          ▼       ▼        ▼
     Scan Engine Database AI Engine
          │
          ▼
     Job Queue / Workers
          │
          ▼
  Tool Adapters / Plugins
          │
          ▼
 External Reconnaissance Tools

---

Core Components

1. Frontend

Responsibilities:

- Project management
- Scan creation
- Tool configuration
- Dashboard
- Live terminal output
- Progress monitoring
- Findings viewer
- Reports
- History
- Settings
- AI summaries

The frontend should never execute security tools directly. All execution requests are sent to the backend.

---

2. Backend

Acts as the central controller.

Responsibilities:

- Authentication (future)
- API endpoints
- Project management
- Job scheduling
- Tool execution
- Result parsing
- Database operations
- AI requests
- Report generation
- File management

---

3. Scan Engine

The Scan Engine coordinates reconnaissance workflows.

Responsibilities include:

- Starting scans
- Monitoring running jobs
- Handling cancellations
- Managing retries
- Tracking progress
- Collecting logs
- Detecting failures
- Storing metadata

---

4. Job Queue

Every scan becomes a background job.

Advantages:

- Multiple concurrent scans
- Non-blocking UI
- Resume capability
- Better resource management
- Scalable execution model

---

5. Worker Processes

Workers execute tool commands independently.

Typical lifecycle:

1. Receive job
2. Validate parameters
3. Execute tool
4. Capture stdout/stderr
5. Parse results
6. Save findings
7. Notify frontend
8. Finish job

---

6. Tool Adapter Layer

Every supported tool should have its own adapter.

Responsibilities:

- Build CLI commands
- Validate options
- Execute safely
- Parse outputs
- Normalize findings
- Handle errors consistently

This abstraction makes replacing or upgrading tools much easier.

---

Data Flow

Typical workflow:

1. User creates a project.
2. User selects a target.
3. User chooses modules or scan profile.
4. Backend creates a scan job.
5. Job enters queue.
6. Worker executes tools.
7. Output is streamed to the GUI.
8. Parsers normalize results.
9. Database stores findings.
10. AI analyzes completed results (optional).
11. Reports are generated.
12. Historical data remains available for later review.

---

Modular Architecture

ReconX is divided into independent modules, including:

- Project Management
- Workspace Management
- Target Management
- Scan Engine
- Tool Integrations
- AI Analysis
- Reporting
- Export
- History
- Plugin System
- Settings
- Notifications
- User Interface
- Database Layer

Each module should communicate through well-defined APIs rather than direct dependencies.

---

Error Handling

The platform should gracefully handle:

- Missing tools
- Invalid parameters
- Permission issues
- Network failures
- Tool crashes
- Timeouts
- Interrupted scans
- Parsing failures

Errors should be visible in both the live terminal and scan history, allowing users to troubleshoot without losing completed findings.

---

Scalability Goals

ReconX should be designed to support:

- Single-user desktop deployments
- Large multi-project environments
- Enterprise team collaboration (future)
- Additional tool integrations without major architectural changes
- AI provider abstraction (supporting multiple LLM backends in the future)

---

Security Principles

Since ReconX orchestrates external tools, it should:

- Validate all user inputs.
- Avoid unsafe shell command construction.
- Execute tools with least privilege where practical.
- Clearly distinguish raw tool output from parsed findings.
- Log execution details for troubleshooting.
- Protect project data and reports from unauthorized access.

---

Extensibility

Future enhancements should be possible through:

- New tool adapters
- Additional parsers
- New reconnaissance modules
- Custom report templates
- AI providers
- Plugin APIs
- External integrations

This modular design allows ReconX to evolve without requiring a complete redesign as new reconnaissance techniques and tools emerge.