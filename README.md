# SEG2102: MySQL vs. MongoDB E-Commerce Performance Benchmark

This repository contains the complete source code, Docker configuration, raw CSV results, generated charts, and execution screenshots for our SEG2102 Database Management final assessment comparing MySQL 8.0 (InnoDB) and MongoDB 7.0 on an identical simulated e-commerce workload.

## Repository Structure

```text
db-benchmark/
├── README.md                       # Setup, reproduction steps, and results summary
├── docker-compose.yml              # Launches local MySQL 8.0 & MongoDB 7.0 containers
├── requirements.txt                # Python dependencies
├── benchmark.py                    # Generates dataset & runs CRUD, Scalability, Integrity, and RBAC tests
├── plot_results.py                 # Generates publication-ready PNG charts from CSV outputs
├── results/
│   ├── crud_results.csv            # 50,000-order CRUD timings
│   ├── scalability_results.csv     # 1k, 10k, and 50k scalability timings
│   ├── integrity_rbac_results.csv  # Data integrity & RBAC test outcomes
│   └── charts/
│       ├── fig1_crud_comparison.png
│       └── fig2_scalability_curves.png
└── screenshots/
    ├── 01_db_running.png           # Docker containers running locally
    ├── 02_crud_scalability.png     # Terminal output: CRUD & scalability timings
    ├── 03_integrity_rbac.png       # Terminal output: Data integrity & RBAC checks
    └── 04_charts_generated.png     # Terminal output: Chart generation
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
   *(Wait ~15 seconds for MySQL to finish initializing.)*

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   *(On Windows, use `py -m pip install -r requirements.txt` if `pip` is not in PATH.)*

3. **Run the benchmark suite:**
   ```bash
   python benchmark.py
   ```
   This script deterministically generates (`seed=42`) an identical simulated e-commerce dataset across 5 entities (`customers`, `products`, `orders`, `order_items`, `payments`) at 1,000, 10,000, and 50,000 orders, executes all CRUD, scalability, data integrity, and RBAC tests, and exports raw CSVs to `results/`.

4. **Generate the charts:**
   ```bash
   python plot_results.py
   ```

## Summary of Recorded Results

### CRUD & Scalability Execution Time (ms)
| Dataset Size | Operation | MySQL (ms) | MongoDB (ms) |
|---|---|---|---|
| 1,000 Orders | INSERT | 78.95 | 49.16 |
| 1,000 Orders | SELECT | 4.79 | 29.52 |
| 1,000 Orders | UPDATE | 7.01 | 6.37 |
| 1,000 Orders | DELETE | 9.30 | 15.19 |
| 10,000 Orders | INSERT | 657.67 | 465.40 |
| 10,000 Orders | SELECT | 6.94 | 56.36 |
| 10,000 Orders | UPDATE | 32.84 | 40.79 |
| 10,000 Orders | DELETE | 61.48 | 206.62 |
| 50,000 Orders | INSERT | 2949.71 | 1988.87 |
| 50,000 Orders | SELECT | 10.54 | 55.16 |
| 50,000 Orders | UPDATE | 152.23 | 191.13 |
| 50,000 Orders | DELETE | 315.45 | 434.43 |

### Data Integrity & Access Control (RBAC)
| Category | Test Scenario | MySQL | MongoDB |
|---|---|---|---|
| Data Integrity | Invalid `customer_id` (FK) | Blocked (Error 1452) | Allowed (Orphaned order) |
| Data Integrity | Order + Payment Rollback | Rolled back cleanly (0 orphans) | Partial write (1 orphan; requires replica set) |
| Access Control | Analyst: Read Orders | Allowed | Allowed |
| Access Control | Analyst: Unauthorized `DELETE` | Denied | Denied |
| Access Control | Staff: Unauthorized `DROP` | Denied | Denied |

## Generated Charts
![CRUD Comparison](results/charts/fig1_crud_comparison.png)

![Scalability Curves](results/charts/fig2_scalability_curves.png)

## Execution Proof Screenshots

### 1. Local Docker Containers Running
![Docker Running](screenshots/01_db_running.png)

### 2. CRUD & Scalability Benchmark Output
![CRUD and Scalability](screenshots/02_crud_scalability.png)

### 3. Data Integrity & RBAC Test Output
![Integrity and RBAC](screenshots/03_integrity_rbac.png)

### 4. Chart Generation Output
![Charts Generated](screenshots/04_charts_generated.png)
