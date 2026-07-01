# Phase 2 Benchmark Report

## System Hardware
- **CPU**: 6 physical / 6 logical cores
- **Memory**: 7.73 GB

## Database Info
- **Version**: 16.14

## Scalability Tests
| Scale (Chunks) | Bulk Insert (s) | Retrieval (ms) | DB Size (MB) | Index Size (MB) |
|----------------|-----------------|----------------|--------------|-----------------|
| 1,000 | 1.36 | 7.50 | 16.90 | 0.71 |
| 10,000 | 19.73 | 3.72 | 149.34 | 58.99 |
| 50,000 | 108.68 | 3.86 | 745.65 | 324.71 |