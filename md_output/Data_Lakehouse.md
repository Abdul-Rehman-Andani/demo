## TECHNICAL GUIDE · SERIES 2 OF 3

## Data Lakehouse Architecture

Unifying low-cost cloud object storage with transactional warehouse reliability.

## 1. The Lakehouse Concept

A data lakehouse is a unified data architecture that combines the low-cost, flexible storage of a data lake with the data management, governance, and ACID transaction guarantees of a data warehouse. By adding a structured metadata and transaction layer directly on top of open file formats (such as Apache Parquet) in cloud object storage, lakehouses allow both business intelligence and machine learning workloads to operate on a single copy of the data.

## 2. Key Architectural Capabilities

- ACID Transactions: Ensures concurrent reads and writes remain consistent, preventing corrupted tables when jobs fail mid-execution.
- Schema Enforcement &amp; Evolution: Validates incoming data against defined schemas while allowing controlled additions or modifications over time.
- Time Travel (Data Versioning): Retains historical snapshots so teams can audit past states, reproduce ML experiments, or roll back accidental changes.
- Decoupled Storage and Compute: Allows independent scaling of inexpensive object storage and elastic compute clusters.
- Open Format Interoperability: Avoids vendor lock-in by storing tables in open formats readable by multiple query engines.

## 3. The Medallion Architecture

Lakehouse implementations commonly organize data into three progressive quality tiers, often called the medallion pattern:

| Layer            | Data State                                     | Primary Purpose                                                           |
|------------------|------------------------------------------------|---------------------------------------------------------------------------|
| Bronze (Raw)     | Unmodified, append-only source data.           | Historical archive, auditability, and full reprocessing capability.       |
| Silver (Cleaned) | Filtered, deduplicated, and conformed records. | Enterprise-wide source of truth for exploratory analysis and ML features. |
| Gold (Curated)   | Aggregated, business-level dimensional models. | High-speed reporting, executive dashboards, and BI consumption.           |

## 4. Open Table Formats

Modern lakehouses rely on open table format layers-such as Delta Lake, Apache Iceberg, and Apache Hudi-to track metadata logs, manage file compaction, handle partition evolution, and optimize query pruning without moving data out of object storage.

Key Takeaway: The lakehouse eliminates the need to maintain separate, duplicated architectures for SQL analytics and AI workloads by bringing warehouse governance directly to open cloud storage.

## 5. Historical Evolution: From Warehouse to Lakehouse

Enterprise analytics architectures evolved across three distinct generations, each solving the bottlenecks of its predecessor while introducing new trade-offs:

| Generation                         | Core Design                                                                 | Key Breakthrough                                                        | Primary Limitation                                                                   |
|------------------------------------|-----------------------------------------------------------------------------|-------------------------------------------------------------------------|--------------------------------------------------------------------------------------|
| 1st Gen: Enterprise Data Warehouse | Coupled compute and proprietary storage optimized for SQL.                  | High-speed BI, ACID guarantees, strict schemas.                         | Expensive at scale; poor support for unstructured data and ML.                       |
| 2nd Gen: Data Lake (Two-Tier)      | Raw files dumped into cheap HDFS/object storage; separate warehouse for BI. | Low storage cost and flexibility for all data formats.                  | Data swamps, no ACID reliability, duplicate pipelines between lake & warehouse.      |
| 3rd Gen: Data Lakehouse            | Open table transaction layer directly over cloud object storage.            | Single copy of data serving both SQL BI and AI/ML with ACID guarantees. | Requires active table maintenance (compaction, vacuuming) and governance discipline. |

## 6. Internals of Open Table Formats

Object stores such as S3 and ADLS are fundamentally immutable key-value blob stores: they cannot natively update a single row inside a Parquet file or guarantee atomic multi-file commits. Open table formats solve this by inserting a lightweight metadata and transaction log layer between query engines and raw Parquet/ORC data files.

## 6.1 Deep Dive: Delta Lake

Delta Lake stores an ordered JSON transaction log inside the \_ delta \_ log/ directory alongside data files. Every write, merge, or delete appends a new numbered commit file (e.g., 000001.json) listing which Parquet files were added or logically removed. Periodic checkpoint Parquet files summarize prior JSON logs so readers reconstruct the exact table snapshot in milliseconds. Optimistic concurrency control allows multiple writers to commit safely without corrupting the log.

## 6.2 Deep Dive: Apache Iceberg

Apache Iceberg uses a hierarchical metadata tree: a Catalog points to the current Metadata File, which references Manifest Lists (storing partition-level min/max stats), which point to Manifest Files tracking individual data files and column-level metrics. Iceberg pioneered hidden partitioning (users query raw timestamp columns without knowing physical partition transforms) and safe partition evolution (changing partition granularity over time without rewriting historical data).

## 6.3 Deep Dive: Apache Hudi

Apache Hudi (Hadoop Upserts Deletes and Incrementals) was built for high-frequency CDC ingestion and streaming upserts. It supports two table types: Copy-on-Write (CoW), which rewrites Parquet files on updates for fast read performance, and Merge-on-Read (MoR), which writes updates into fast delta log files and compacts them asynchronously in the background to minimize write latency.

| Capability            | Delta Lake                                   | Apache Iceberg                                                 | Apache Hudi                                     |
|-----------------------|----------------------------------------------|----------------------------------------------------------------|-------------------------------------------------|
| Metadata Architecture | Sequential JSON commit log + checkpoints.    | Hierarchical snapshot & manifest tree.                         | Timeline log + file groups (base + delta logs). |
| Partition Evolution   | Supported via Liquid Clustering / metadata.  | Native first-class hidden partition evolution.                 | Supported with index- based routing.            |
| Update Strategy       | Copy-on-Write + Deletion Vectors (MoR-like). | Copy-on-Write & Merge-on-Read (equality/position deletes).     | Native CoW and MoR with pluggable indexing.     |
| Ecosystem Strength    | Spark, Databricks, Trino, DuckDB, Snowflake. | Broad multi-engine (Trino, Snowflake, Spark, Flink, BigQuery). | Heavy CDC, Flink streaming, AWS EMR/Athena.     |

## 7. Designing the Medallion Architecture at Scale

While conceptually simple, implementing Bronze, Silver, and Gold layers effectively in production requires strict operational boundaries:

## 7.1 Bronze Layer (Raw Ingestion)

The Bronze layer captures source data exactly as it arrived, preserving original payload schemas alongside technical metadata columns (\_ ingested \_ at, \_ source \_ file, \_ batch \_ id). It is appendonly and never overwritten destructively, ensuring teams can replay and rebuild downstream Silver and Gold tables whenever business logic changes or a bug is discovered.

## 7.2 Silver Layer (Conformed &amp; Enriched)

The Silver layer represents the validated, deduplicated, enterprise-wide source of truth. Records are parsed from nested JSON into typed columns, null anomalies are quarantined, PII fields are tokenized or hashed, and entities are joined across operational sources (e.g., unifying CRM leads with billing accounts). Data scientists frequently pull ML training features directly from Silver tables.

## 7.3 Gold Layer (Consumption-Ready Data Products)

Gold tables are shaped specifically for downstream consumers-typically star schemas, aggregated daily KPI rollups, or pre-computed feature vectors. Strict SLAs, business glossary documentation, and query acceleration techniques (clustering, materialized views) ensure sub-second dashboard responsiveness.

## 8. Table Maintenance &amp; Physical Optimization

Because object-store tables are append-friendly and copy-on-write, continuous streaming writes or frequent row updates degrade performance unless proactive maintenance jobs run regularly:

- File Compaction (Bin-Packing): Merges thousands of small Parquet files generated by streaming jobs into balanced 128 MB-512 MB files to dramatically reduce listing overhead and improve scan throughput.
- Data Clustering / Z-Ordering: Co-locates related records along multi-dimensional filter keys (such as tenant \_ id and event \_ date) inside the same files, maximizing min/max statistics pruning so queries skip 90%+ of irrelevant data.
- Vacuuming &amp; Snapshot Expiration: Physically deletes orphaned data files no longer referenced by active metadata logs once the configured time-travel retention window (e.g., 7-30 days) expires, preventing runaway cloud storage bills.
- Deletion Vectors / Position Deletes: Marks individual rows as deleted in lightweight bitmap sidecar files instead of rewriting entire 256 MB Parquet files on single-row GDPR deletes.

## 9. Unified Governance &amp; Data Catalogs

Without centralized governance, a lakehouse quickly devolves into an ungoverned swamp. Modern lakehouse catalogs (such as Unity Catalog, Apache Polaris, AWS Glue, and Project Nessie) provide a single control plane across SQL engines, notebooks, and ML frameworks:

- Fine-Grained Access Control: Enforces table, column, and row-level permissions consistently regardless of whether a user queries via Spark, Trino, Python, or a BI tool.
- Automated Lineage Capture: Tracks exact column-to-column transformations from raw ingestion files through Gold dashboards and deployed machine learning models.

- Discovery &amp; Metadata Tagging: Indexes schemas, freshness metrics, usage popularity, and sensitivity classifications (e.g., PII, Financial) in a searchable portal.
- Multi-Modal Asset Management: Governs tabular data alongside unstructured files (PDFs, images, audio), vector embeddings, and registered ML model artifacts.

## 10. Query Engines &amp; Decoupled Compute

Because lakehouse tables live in open formats on object storage, organizations are no longer locked into a single vendor's compute engine. Teams select the optimal engine for each workload operating against the exact same underlying table:

| Workload Type                | Recommended Engine Class                  | Why It Fits                                                                            |
|------------------------------|-------------------------------------------|----------------------------------------------------------------------------------------|
| Heavy Distributed ETL & ML   | Apache Spark / PySpark / Ray              | Elastic horizontal scaling across large batch and feature-engineering jobs.            |
| Interactive Federated SQL    | Trino / Presto / Photon                   | Low-latency MPP execution for ad-hoc analyst queries and BI dashboards.                |
| Single-Node Local Analytics  | DuckDB / Polars                           | Zero-cluster overhead for fast exploration of gigabyte-scale Parquet/Iceberg datasets. |
| Continuous Stream Processing | Apache Flink / Spark Structured Streaming | Stateful event-time windowing and low-latency upserts into MoR/Delta tables.           |

## 11. Supporting AI, ML &amp; GenAI Workloads

The lakehouse excels at bridging traditional BI with modern artificial intelligence:

- Reproducible ML Training: Time-travel snapshots guarantee engineers can re-train a model six months later on the exact dataset version originally used.
- Feature Stores: Silver and Gold tables serve offline training batches while syncing low-latency snapshots to online key-value stores for real-time inference.
- Unstructured Data &amp; RAG Pipelines: Object storage natively houses PDFs, transcripts, and images alongside metadata tables and chunked vector embeddings used by Retrieval-Augmented Generation (RAG) applications.

## 12. Streaming Lakehouse Patterns

Modern lakehouses support unified batch and streaming pipelines using the same table format and engine API. A continuous streaming job reads from Kafka, applies stateless validation, and writes directly to a Bronze table every few seconds. Downstream Silver jobs read from the Bronze table incrementally (treating the table itself as a streaming source), deduplicate events, and apply SCD Type 2 merges into Gold tables-all with end-to-end exactly-once semantics.

## 13. Migration Blueprint: Legacy Warehouse to Lakehouse

1. Audit &amp; Inventory: Catalog existing warehouse schemas, query patterns, ETL scripts, and SLA requirements.
2. Establish Object Storage &amp; Governance Foundation: Provision cloud buckets, IAM policies, KMS encryption, and a centralized metadata catalog before ingesting data.
3. Build Dual-Write Ingestion: Land new raw data into Bronze open-format tables alongside the existing pipeline to verify completeness.
4. Migrate Transformations Incrementally: Convert high-cost, low-risk batch marts first using automated parity checks (comparing row counts, sums, and hashes against the legacy warehouse).
5. Optimize &amp; Cut Over BI: Apply clustering/compaction, validate dashboard latency, redirect BI connectors, and decommission legacy compute clusters.

## 14. Common Lakehouse Anti-Patterns to Avoid

- Skipping Compaction: Allowing streaming writes to accumulate millions of kilobyte-sized files until simple COUNT(*) queries time out.
- Using Bronze Directly in BI: Exposing uncleaned, unstable raw JSON schemas to executive dashboards, creating brittle reporting.
- Over-Partitioning: Partitioning tables by high-cardinality columns (such as user \_ id or exact timestamps), which explodes metadata size and creates tiny files.
- Ignoring Vacuum Schedules: Retaining years of obsolete Parquet snapshots indefinitely and paying unnecessarily high cloud storage costs.