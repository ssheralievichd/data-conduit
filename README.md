# DataConduit: Event-Driven ETL Pipeline

## Project Overview

**DataConduit** is a robust, event-driven Extract, Transform, and Load (ETL) pipeline designed to periodically scrape job listing data, normalize complex fields like salary ranges, and persist the clean, structured results into a PostgreSQL database.

This project demonstrates proficiency in asynchronous task management (Celery), container orchestration (Docker Compose), structured configuration (Pydantic), and advanced data transformation (Pandas).

## 🚀 Key Features

* **Event-Driven Scheduling:** Utilizes **Celery Beat** to schedule the ETL task (`scrape_jobs`) for automatic, periodic execution (e.g., every 6 hours).

* **Asynchronous Task Processing:** **Celery Worker** handles the long-running I/O operations (Extraction/Loading) using a **Redis** message broker and backend for high throughput and reliability.

* **Resilience and Retries:** ETL tasks are configured for automatic retries and late acknowledgment (`task_acks_late=True`) to ensure data integrity during transient failures.

* **Structured Configuration:** Configuration is managed using **Pydantic Settings**, which validates environment variables for all service connections (PostgreSQL, Redis) at runtime.

* **Data Normalization:** The Transformation phase uses **Pandas** to clean data, normalize textual salary ranges into a consistent numerical format (`salary_usd_min`), and filter records.

* **Idempotent Loading:** The Load phase prevents data duplication by checking for unique constraint violations (`source_url`) before insertion.

* **Containerized Infrastructure:** All services (DB, Redis, Scheduler, Worker) are orchestrated via **Docker Compose** for consistent, environment-agnostic deployment.

## 📐 System Architecture

The DataConduit system is composed of four primary containers managed by Docker Compose:

1. **DB (PostgreSQL 15):** The persistent storage layer for the processed `JobListing` data.

2. **Redis:** Serves as both the **message broker** (queue) for Celery tasks and the **result backend**.

3. **Beat (Celery Scheduler):** Triggers the `scrape_jobs` task on a set schedule.

4. **Worker (Celery Worker):** Consumes tasks from the Redis queue and executes the ETL logic defined in `app/tasks.py`.

## ⚙️ Setup and Execution

### Prerequisites

* Docker and Docker Compose

* A Python environment (for initial setup and Alembic commands)

### 1. Initialize Project Structure

The project relies on a single initial migration script.

### 2. Run the System

The `docker-compose.yml` includes an `app_init` service that handles waiting for the DB and running migrations before the workers start.

1. Build and start all services in detached mode (-d)

```sh
docker compose up --build -d
```

2. Check the status of containers

```sh
docker compose ps
```

Ensure all containers are running and 'app_init' has exited successfully.

The 'worker' and 'beat' logs will show the task execution.

3. View the logs from the worker to see ETL activity (Extraction, Loading)

```sh
docker compose logs -f worker
```

### 3. Accessing the Database (Optional)

You can inspect the results directly in the database once the worker has run a cycle:

```sh
docker exec -it dataconduit_db psql -U dataconduit_user dataconduit_db
```

Once inside psql:

```sql
SELECT id, title, company, salary_usd_min FROM job_listings LIMIT 5;
\q

```

## 🗃️ Data Model (`JobListing`)

| **Field** | **Data Type** | **Description** | **Constraints** |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | Primary key. | Auto-incrementing |
| `title` | `String` | The job title. | Not Null |
| `company` | `String` | The employing company. | Not Null |
| `location` | `String` | Geographical location or remote status. | Nullable |
| `salary_usd_min` | `Float` | **Normalized** minimum salary value (USD). | Nullable |
| `source_url` | `String` | Original URL of the job post. | **Unique**, Not Null |
| `extracted_at` | `DateTime` | Timestamp of when the record was inserted. | Server Default (`now()`) |
| `raw_status` | `String` | Status flag for tracking the record's origin. | Nullable |
