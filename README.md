# SEG2102: MySQL vs. MongoDB E-Commerce Performance Benchmark

This repository contains the complete source code, Docker configuration, raw CSV results, generated IEEE charts, and execution screenshots for our **SEG2102 Database Management** final assessment comparing **MySQL 8.0 (InnoDB)** and **MongoDB 7.0 (WiredTiger)** across **5 independent trials per dataset scale** on an identical simulated e-commerce workload.

## Repository Structure

```text
db-benchmark/
├── README.md                           # Setup, reproduction steps, and results summary
├── docker-compose.yml                  # Launches local MySQL 8.0 & MongoDB 7.0 containers
├── requirements.txt                    # Python dependencies
├── benchmark.py                        # 5-trial CRUD, Scalability, Throughput, Storage, Indexing, Integrity & RBAC tests
├── plot_results.py                     # Generates 3 publication-ready IEEE PNG charts from CSV outputs
├── crud_results.csv                    # 50,000-order CRUD latency (Mean ± Std) & throughput
├── scalability_results.csv             # 1k, 10k, and 50k scalability latency & throughput
├── storage_index_results.csv           # Disk footprint (MB) & indexed vs. unindexed range query latency
├── integrity_rbac_results.csv          # Data integrity & RBAC test outcomes
├── charts/
│   ├── fig1_crud_comparison.png        # 50k CRUD latency with ± Std error bars
│   ├── fig2_scalability_curves.png     # 1k–50k scalability curves with ± Std error bars
│   └── fig3_throughput_storage_index.png # Throughput, storage footprint, and index impact
└── screenshots/
    ├── 01_db_running.png               # Docker containers running locally
    ├── 02_crud_scalability.png         # Terminal output: 5-trial CRUD, scalability & throughput
    ├── 03_integrity_rbac.png           # Terminal output: Storage, indexing, data integrity & RBAC
    └── 04_charts_generated.png         # Terminal output: Chart generation
```

## Prerequisites
* **Docker Desktop** (running locally)
* **Python 3.10+**

## How to Reproduce the Results

1. **Start MySQL 8.0 and MongoDB 7.0 locally:**
   ```bash
   docker compose up -d
   docker ps
   ```
   *(Wait ~15–20 seconds for MySQL 8.0 to finish initializing.)*

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   *(On Windows, use `py -m pip install -r requirements.txt` if `pip` is not in PATH.)*

3. **Run the extended benchmark suite (5 trials per scale):**
   ```bash
   python benchmark.py
   ```
   This script deterministically generates (`seed=42`) an identical simulated e-commerce dataset across 5 entities (`customers`, `products`, `orders`, `order_items`, `payments`) at **1,000**, **10,000**, and **50,000 orders**, records `Mean ± Std` latency, throughput (`rec/s`), storage footprint (`MB`), indexed vs. unindexed query speedup, data integrity, and RBAC enforcement, and exports raw CSVs to `results/`.

4. **Generate all 3 IEEE charts:**
   ```bash
   python plot_results.py
   ```

## Summary of Recorded Results

### 1. CRUD Latency (Mean ± Std, 5 Trials) & Throughput Across Scales
| Dataset Size | Operation | MySQL Latency (ms) | MySQL Throughput (rec/s) | MongoDB Latency (ms) | MongoDB Throughput (rec/s) |
|---|---|---|---|---|---|
| 1,000 Orders | INSERT | 98.06 ± 16.01 | 34,672.6 | 50.35 ± 10.87 | 67,527.3 |
| 1,000 Orders | SELECT | 9.24 ± 10.36 | 27,813.9 | 32.80 ± 1.69 | 7,835.4 |
| 1,000 Orders | UPDATE | 8.06 ± 0.92 | 31,885.9 | 6.71 ± 2.19 | 38,301.0 |
| 1,000 Orders | DELETE | 12.26 ± 1.63 | 63,866.2 | 18.91 ± 1.73 | 41,406.7 |
| 10,000 Orders | INSERT | 785.81 ± 32.10 | 40,976.8 | 350.30 ± 42.18 | 91,921.2 |
| 10,000 Orders | SELECT | 8.85 ± 0.26 | 56,497.2 | 58.17 ± 3.79 | 8,595.5 |
| 10,000 Orders | UPDATE | 37.95 ± 4.90 | 67,351.8 | 42.71 ± 3.80 | 59,845.5 |
| 10,000 Orders | DELETE | 73.69 ± 5.59 | 102,388.4 | 102.95 ± 6.51 | 73,288.0 |
| 50,000 Orders | INSERT | 2974.86 ± 131.35 | 53,851.3 | 1828.92 ± 306.80 | 87,592.7 |
| 50,000 Orders | SELECT | 8.87 ± 1.37 | 56,369.8 | 60.57 ± 3.49 | 8,254.9 |
| 50,000 Orders | UPDATE | 160.59 ± 4.39 | 79,251.5 | 200.32 ± 4.57 | 63,533.3 |
| 50,000 Orders | DELETE | 427.32 ± 62.07 | 87,461.4 | 473.06 ± 22.52 | 79,004.8 |

### 2. Storage Footprint & Indexing Impact (50,000 Orders)
| Quantitative Metric | MySQL 8.0 (InnoDB) | MongoDB 7.0 (WiredTiger) | Key Observation |
|---|---|---|---|
| Data Size (MB) | 9.078 | 3.695 | MongoDB 59.3% smaller |
| Index Size (MB) | 9.094 | 2.648 | MongoDB 70.9% smaller |
| Total Storage Footprint (MB) | 18.172 | 6.344 | MongoDB 65.1% smaller (WiredTiger compression) |
| Unindexed Range Query (ms) | 19.54 ± 0.20 | 38.46 ± 2.96 | MySQL 49.2% faster on full scan |
| Indexed Range Query (ms) | 11.86 ± 1.12 | 15.91 ± 3.93 | MySQL 25.5% faster with B-tree index |
| Index Speedup (%) | 39.3% faster | 58.6% faster | Indexing yields larger gain on MongoDB |

### 3. Data Integrity & Access Control (RBAC)
| Category | Test Scenario | MySQL 8.0 | MongoDB 7.0 |
|---|---|---|---|
| Data Integrity | Invalid `customer_id` (FK) | Blocked (Error 1452) | Allowed (Orphaned order) |
| Data Integrity | Order + Payment Rollback | Rolled back cleanly (0 orphans) | Partial write (1 orphan; requires replica set) |
| Access Control | Analyst: Read Orders | Allowed | Allowed |
| Access Control | Analyst: Unauthorized `DELETE` | Denied | Denied |
| Access Control | Staff: Unauthorized `DROP` | Denied | Denied |

## Generated Charts
![CRUD Comparison](charts/fig1_crud_comparison.png)

![Scalability Curves](charts/fig2_scalability_curves.png)

![Throughput, Storage, and Index Impact](charts/fig3_throughput_storage_index.png)

## Execution Proof Screenshots

### 1. Local Docker Containers Running
![Docker Running](screenshots/01_db_running.png)

### 2. 5-Trial CRUD, Scalability & Throughput Output
![CRUD and Scalability](screenshots/02_crud_scalability.png)

### 3. Storage Footprint, Indexing, Data Integrity & RBAC Output
![Integrity and RBAC](screenshots/03_integrity_rbac.png)

### 4. Chart Generation Output
![Charts Generated](screenshots/04_charts_generated.png)
