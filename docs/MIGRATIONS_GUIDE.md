# Database Migrations Guide (Alembic)

This project now uses **Alembic** to manage database schema migrations asynchronously. This completely replaces the old, unreliable method of using `Base.metadata.create_all` supplemented by error-prone raw SQLite `ALTER TABLE` queries in `app/startup.py`.

## Why Alembic?
1. **Deterministic Upgrades:** Explicitly versioned migration scripts ensure the schema is identical across all developer machines, staging, and production environments (especially PostgreSQL).
2. **Safe Alterations:** Alembic generates the appropriate `ALTER` scripts, preventing data loss when adding, dropping, or modifying columns. 

---

## Developer Workflow (Local Environment)

### 1. Generating a Migration
Whenever you modify an existing SQLAlchemy model in the codebase (e.g. adding a column, changing a data type), you **must** generate a new migration script before starting the server.

```bash
# 1. Activate your virtual environment
.\venv\Scripts\activate  # Windows
source venv/bin/activate # Mac/Linux

# 2. Automatically generate the migration script
alembic revision --autogenerate -m "Add new column to users"
```
Alembic will compare your Python models against your local database and output a new file in `migrations/versions/`.

### 2. Applying Migrations
Once the migration file is generated (or if you just pulled new code from main), you must apply the changes to your database:
```bash
alembic upgrade head
```

### 3. Verifying Parity
You can at any point verify that your database schema perfectly matches your SQLAlchemy models by running the CI validation script:
```bash
python scripts/check_migrations.py
```
*(If this script fails in CI, it means someone modified a model but forgot to run `alembic revision --autogenerate` and commit the resulting file).*

---

## Production Deployment Workflow (Render / PostgreSQL)

In `app/startup.py`, `Base.metadata.create_all` has been **disabled entirely** for production. The application will no longer attempt to guess schema changes on boot.

### Updating `render.yaml`
To ensure migrations are safely applied during the deployment phase, your `render.yaml` (or Render dashboard configuration) `buildCommand` must be updated to execute Alembic before the web server spins up.

**Existing Example Build Command:**
```bash
pip install -r requirements.txt
```

**New Build Command:**
```bash
pip install -r requirements.txt && alembic upgrade head
```
*Note: Depending on your Render setup, this might be in your `render.yaml` as `buildCommand` under the web service.*

### Migrating an Existing Production Database (Important!)
If your production PostgreSQL database **already exists** and currently matches the previous codebase state, running `alembic upgrade head` right now will fail because Alembic attempts to recreate tables that are already there.
**If your Prod DB already has all the tables:**
You must tell Alembic that the production database is already up to date with the `initial_baseline` migration. Do this **once** via the Render Shell before the next automated deploy:
```bash
alembic stamp head
```
This simply marks the database as up to date without attempting to create any tables. All future deployments using `alembic upgrade head` will then work perfectly.

### Rolling Back
If a deployment fails due to a bad schema change, you can instantly roll back the schema one version:
```bash
alembic downgrade -1
```
