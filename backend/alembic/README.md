# Migrations
MVP uses SQLAlchemy `create_all` on startup (see app/models.py init_db).
Before production schema changes, initialise Alembic:
  pip install alembic && alembic init alembic
  set sqlalchemy.url from DATABASE_URL, target_metadata = app.models.Base.metadata
  alembic revision --autogenerate -m "change" && alembic upgrade head
