# Part 5 — Reconnaissance Modules



Overview

ReconX organizes reconnaissance into independent modules. Each module focuses on a specific phase of information gathering while sharing a common interface, database, reporting system, and AI analysis pipeline.

Each module should provide:

- Dedicated GUI page
- Tool selection
- Configuration panel
- Common CLI options exposed through the UI
- Live terminal output
- Progress indicator
- Structured findings table
- Scan history
- Export support
- AI analysis integration

---

1. OSINT Module

Purpose

Collect publicly available information about an organization, domain, or target.

Capabilities

- Employee enumeration
- Email harvesting
- Social media discovery
- Company profiling
- WHOIS lookup
- ASN lookup
- Organization metadata
- Business information
- Job posting analysis
- Google dorking
- Search engine discovery
- Public breach references
- Certificate Transparency lookups
- Internet archive references

Outputs

- Email addresses
- Employee names
- Organization details
- Technology hints
- Social profiles
- External links
- Related domains

---

2. Domain Intelligence Module

Collect domain-level information including:

- WHOIS
- Registrar
- Registration dates
- Expiration dates
- Name servers
- DNSSEC
- Domain status
- Contact information (when publicly available)

---

3. DNS Enumeration Module

Discover DNS records.

Record Types

- A
- AAAA
- MX
- TXT
- NS
- SOA
- CNAME
- PTR
- SRV
- CAA

Additional capabilities:

- Zone transfer testing
- Wildcard detection
- Resolver validation
- DNS misconfiguration checks

---

4. Subdomain Enumeration Module

Purpose

Discover subdomains using passive and active techniques.

Methods

- Passive sources
- Certificate Transparency
- Search engines
- APIs
- Brute force
- Wordlists
- Permutations
- Recursive enumeration

Outputs

- Subdomains
- Resolved IPs
- Status
- Source
- Discovery method

---

5. IP Intelligence Module

Gather information about discovered IP addresses.

Information

- ASN
- ISP
- Country
- Region
- Hosting provider
- Reverse DNS
- Geolocation
- Ownership

---

6. Port Scanning Module

Discover exposed network services.

Features

- TCP scanning
- UDP scanning
- Top ports
- Full port scan
- Custom ports
- Service detection
- Version detection
- Host discovery
- Timing profiles

Outputs:

- Open ports
- Services
- Versions
- States

---

7. Service Enumeration Module

Further enumerate discovered services.

Examples:

- HTTP
- HTTPS
- FTP
- SSH
- SMTP
- SMB
- RDP
- LDAP
- DNS
- NTP
- SNMP
- Database services

---

8. HTTP Probe Module

Verify live web services.

Collect:

- Status codes
- Redirects
- Response titles
- Content length
- Technologies
- Headers
- TLS information
- Server banners

---

9. Web Crawling Module

Discover additional resources.

Capabilities:

- Recursive crawling
- JavaScript parsing
- Endpoint discovery
- Parameter extraction
- Form discovery
- Robots.txt
- Sitemap.xml
- Link extraction

---

10. URL Discovery Module

Aggregate URLs from multiple sources.

Sources may include:

- Historical archives
- Crawling
- Public datasets
- Search indexing

Outputs:

- URLs
- Parameters
- Paths
- Archived resources

---

11. Directory & File Discovery Module

Discover hidden content.

Capabilities:

- Directory brute forcing
- File discovery
- Extension discovery
- Backup file detection
- Configuration file detection

Outputs:

- Accessible paths
- Status codes
- Response sizes
- Interesting files

---

12. JavaScript Analysis Module

Analyze JavaScript assets.

Extract:

- Endpoints
- API references
- Secrets
- Tokens
- Internal paths
- Comments
- Source maps
- Libraries

---

13. API Discovery Module

Identify exposed APIs.

Capabilities:

- REST endpoint discovery
- GraphQL detection
- OpenAPI/Swagger detection
- Version discovery
- Parameter extraction

---

14. Technology Fingerprinting Module

Detect technologies used by the target.

Examples:

- Web servers
- Frameworks
- Languages
- Libraries
- CMS platforms
- Reverse proxies
- CDNs
- Analytics
- Security headers

---

15. CMS Detection Module

Identify content management systems.

Examples:

- WordPress
- Joomla
- Drupal
- Ghost
- Magento
- Shopify
- Wix
- Squarespace

---

16. Screenshot Module

Capture visual evidence of web assets.

Features:

- Homepage screenshots
- Full-page capture
- Thumbnail generation
- Failed capture tracking
- Screenshot gallery

---

17. Secret Discovery Module

Identify exposed sensitive information.

Examples:

- API keys
- Access tokens
- Cloud credentials
- JWTs
- Private keys
- OAuth secrets
- Configuration secrets

---

18. Git Exposure Module

Check for exposed version-control artifacts.

Examples:

- .git directory exposure
- Repository metadata
- Commit references
- Public Git leaks

---

19. Historical Intelligence Module

Aggregate historical information.

Examples:

- Archived URLs
- Previous technologies
- Historic DNS
- Historic endpoints

---

20. Vulnerability Scanning Module

Coordinate vulnerability discovery using supported scanners.

Examples:

- Known CVE detection
- Misconfiguration checks
- Template-based scanning
- Risk categorization

---

21. Visual Findings Module

Present reconnaissance data through:

- Charts
- Timelines
- Network relationships
- Host maps
- Service summaries
- Technology distributions
- Finding severity breakdowns

---

Common Features Across All Modules

Every module should include:

- Modern configuration panel
- Validation of user input
- Live terminal output
- Progress indicator
- Pause/Cancel support (where applicable)
- Structured findings table
- Search and filtering
- Result deduplication
- History
- Export (HTML, JSON, CSV, Markdown, PDF where applicable)
- AI-assisted explanation of findings
- Error reporting and retry options

These modules form the functional backbone of ReconX and are intended to work together through shared data models and unified project management, allowing users to perform comprehensive reconnaissance from a single interface.