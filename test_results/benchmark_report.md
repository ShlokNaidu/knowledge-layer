# Phase 2 Benchmark Report

## System Hardware
- **CPU**: 6 physical / 6 logical cores
- **Memory**: 7.73 GB

## Database Info
- **Version**: 16.14

## Scalability Tests
| Scale (Chunks) | Bulk Insert (s) | Retrieval (ms) | DB Size (MB) | Index Size (MB) |
|----------------|-----------------|----------------|--------------|-----------------|
| 1,000 | 1.43 | 7.98 | 16.92 | 0.73 |
| 10,000 | 17.89 | 4.30 | 134.38 | 44.04 |