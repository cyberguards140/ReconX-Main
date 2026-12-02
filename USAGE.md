# ReconX Usage Guide

## Basic Invocation
```bash
reconx workflow list
reconx workflow plan domain_recon example.com
reconx workflow run domain_recon example.com
reconx scan quick example.com --tool httpx
```

## System Checks
```bash
reconx doctor
```

## Logs
Execution logs are stored safely in `logs/reconx.log` and `logs/errors.log` utilizing 10MB file rotation limits.
