# Part 6 — Tool Integrations



Integration Philosophy

A tool is considered fully integrated only when it includes:

- Native GUI implementation
- Tool-specific configuration panel
- Support for the most commonly used CLI arguments
- Input validation
- Live terminal output
- Progress indicator
- Scan cancellation
- Structured findings table
- Result parser
- Database storage
- Scan history
- Export support
- AI analysis integration
- Error handling
- Logging

Simply executing a CLI command is not considered full integration.

---

Passive Reconnaissance Tools

Subfinder

Purpose

Passive subdomain enumeration.

GUI Features

- Domain input
- Source selection
- Recursive mode
- Silent mode
- Rate limiting
- Output options

Findings

- Subdomains
- Source
- Resolution status

---

Assetfinder

Purpose:
Additional passive subdomain discovery.

GUI:

- Domain input
- Source options
- Merge results
- Deduplicate

---

Findomain

Purpose:
Fast passive subdomain enumeration.

GUI:

- Domain input
- Recursive enumeration
- Resolver options

---

Amass

Purpose:
Comprehensive asset discovery.

GUI Features:

- Passive mode
- Active mode
- Enumeration depth
- Brute force
- Recursive mode
- Wordlists
- ASN support
- Organization mode
- Configuration profiles

Outputs:

- Subdomains
- DNS records
- Infrastructure mapping
- Graph relationships

---

DNS Tools

DNSx

Capabilities:

- DNS resolution
- Record enumeration
- Wildcard detection
- Resolver selection
- Retry control

Outputs:

- A
- AAAA
- MX
- TXT
- CNAME
- NS
- SOA
- CAA

---

HTTP Tools

HTTPx

Capabilities:

- Status codes
- Titles
- Technologies
- Headers
- CDN detection
- TLS information
- Redirect following
- HTTP methods
- Response timing

GUI should expose the commonly used options without requiring users to remember CLI syntax.

---

Web Crawlers

Katana

Capabilities:

- Depth control
- JavaScript crawling
- Form discovery
- Robots parsing
- Sitemap parsing
- Passive sources
- Headless mode (where supported)

Outputs:

- URLs
- Parameters
- Forms
- Scripts
- Endpoints

---

Hakrawler

Purpose:

Lightweight endpoint discovery.

GUI:

- Crawl depth
- Threads
- Timeout
- Extensions

---

Historical URL Tools

Gau

Collect URLs from historical sources.

Outputs:

- Archived URLs
- Parameters
- Paths

---

Waybackurls

Purpose:

Retrieve archived URLs from the Internet Archive and related sources.

---

Port Scanning

Naabu

Capabilities:

- Fast TCP scanning
- Host discovery
- Port selection
- Rate control
- Service detection (where applicable)

Outputs:

- Open ports
- Host status

---

Masscan

Capabilities:

- Internet-scale scanning
- High-speed port discovery
- Rate configuration
- Interface selection

Because of its power, the GUI should clearly warn users about scan scope and resource usage.

---

Nmap

One of the most feature-rich integrations.

GUI should expose:

- Target input
- Scan types
- Host discovery
- Port ranges
- Timing templates
- Service detection
- Version detection
- OS detection
- NSE script selection
- Output formats
- Performance settings

Outputs:

- Open ports
- Services
- Versions
- OS guesses
- Scripts
- Host information

---

Directory Enumeration

ffuf

GUI:

- URL input
- Wordlist
- Extensions
- Match/Filter status codes
- Threads
- Rate
- Headers
- Cookies
- Recursion

Outputs:

- Directories
- Files
- Status
- Size
- Words
- Lines

---

Gobuster

Capabilities:

- Directory discovery
- DNS mode
- VHost discovery
- File enumeration

---

Feroxbuster

Capabilities:

- Recursive scanning
- Large-scale enumeration
- Extension discovery
- Rate limiting
- Filtering

---

Screenshot Tool

Gowitness

Capabilities:

- Screenshot capture
- Thumbnail generation
- TLS information
- HTTP metadata
- Screenshot gallery integration

---

Vulnerability Scanner

Nuclei

GUI Features:

- Template selection
- Severity filters
- Tags
- Workflows
- Rate limits
- Concurrency
- Custom templates
- Update templates

Outputs:

- Vulnerability name
- Severity
- Matched URL
- Evidence
- Template ID
- CVE (if applicable)

---

Supporting Utilities

Future integrations may include utilities for:

- WHOIS
- ASN lookups
- Certificate Transparency
- Robots.txt retrieval
- Sitemap discovery
- Header analysis
- Security header validation
- TLS inspection
- WAF detection
- CDN detection

---

Unified Findings Model

Regardless of which tool generates results, ReconX should normalize findings into common categories such as:

- Domains
- Subdomains
- Hosts
- IP addresses
- Ports
- Services
- URLs
- Technologies
- DNS records
- Screenshots
- Secrets
- Vulnerabilities
- Historical URLs

This enables correlation between tools and avoids duplicated information.

---

Tool Health Monitoring

ReconX should periodically verify:

- Tool installation
- Version information
- Executable path
- Required dependencies
- Update availability (optional)
- Configuration validity

A "Doctor" or diagnostics page can summarize the health of the installation and help troubleshoot issues before scans are started.

---

Future Integration Criteria

Any new tool added to ReconX should meet the same integration standards:

- Full GUI support
- Robust parsing
- Structured storage
- History tracking
- Export compatibility
- AI-assisted analysis
- Consistent user experience

This ensures that every tool behaves like a native ReconX feature rather than an external command wrapper.