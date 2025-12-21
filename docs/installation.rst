Installation
============

Requirements
------------

* Python 3.11+
* PostgreSQL 16+
* Redis 7+
* Docker & Docker Compose (recommended)
* `uv <https://github.com/astral-sh/uv>`_ package manager

Quick Start with Docker
------------------------

1. Clone the repository::

    git clone <repository-url>
    cd goit-pythonweb-hw-12

2. Create `.env` file::

    cp .env.example .env

3. Edit `.env` with your configuration (see .env.example for details)

4. Start all services::

    docker-compose up -d

5. Access the API:

   * API: http://localhost:8000
   * Swagger UI: http://localhost:8000/docs
   * ReDoc: http://localhost:8000/redoc

Manual Installation
-------------------

1. Install uv::

    curl -LsSf https://astral.sh/uv/install.sh | sh

2. Install dependencies::

    uv sync

3. Set up PostgreSQL and create database::

    createdb contacthub_db

4. Create and configure `.env` file

5. Run migrations::

    uv run alembic upgrade head

6. Run the application::

    uv run fastapi dev src/main.py
