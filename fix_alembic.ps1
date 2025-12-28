Write-Host "Fixing Alembic Configuration..." -ForegroundColor Cyan

# 1. حذف فایلهای قدیمی
if (Test-Path "alembic.ini") {
    Remove-Item -Path "alembic.ini" -Force
    Write-Host "✓ Removed old alembic.ini" -ForegroundColor Yellow
}

if (Test-Path "alembic") {
    Remove-Item -Path "alembic" -Recurse -Force
    Write-Host " Removed old alembic directory" -ForegroundColor Yellow
}

# 2. ایجاد alembic.ini با encoding درست
$alembicIniContent = @"
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S

[db]
sqlalchemy.url = sqlite:///./library.db
"@

# ذخیره با encoding درست (UTF-8 بدون BOM)
[System.IO.File]::WriteAllText("alembic.ini", $alembicIniContent, [System.Text.Encoding]::UTF8)

Write-Host " Created alembic.ini" -ForegroundColor Green

# 3. ایجاد پوشهها
New-Item -ItemType Directory -Path "alembic" -Force
New-Item -ItemType Directory -Path "alembic\versions" -Force

Write-Host " Created alembic directories" -ForegroundColor Green

# 4. ایجاد env.py
$envPyContent = @"
import os
import sys
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# Add app to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

# Import Base from your project
try:
    from app.db.base import Base
    target_metadata = Base.metadata
except ImportError:
    # If models aren't ready yet, create empty metadata
    from sqlalchemy.ext.declarative import declarative_base
    Base = declarative_base()
    target_metadata = Base.metadata

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    # Use SQLite by default
    database_url = os.getenv("DATABASE_URL", "sqlite:///./library.db")
    config.set_main_option("sqlalchemy.url", database_url)
    
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata
        )
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
"@

[System.IO.File]::WriteAllText("alembic\env.py", $envPyContent, [System.Text.Encoding]::UTF8)

Write-Host " Created alembic/env.py" -ForegroundColor Green

# 5. ایجاد script.py.mako
$scriptMakoContent = @"
\"\"\"\${message}

Revision ID: \${up_revision}
Revises: \${down_revision | comma,n}
Create Date: \${create_date}

\"\"\"
from alembic import op
import sqlalchemy as sa
\${imports if imports else ""}

# revision identifiers, used by Alembic.
revision = \${repr(up_revision)}
down_revision = \${repr(down_revision)}
branch_labels = \${repr(branch_labels)}
depends_on = \${repr(depends_on)}


def upgrade() -> None:
    \${upgrades if upgrades else "pass"}


def downgrade() -> None:
    \${downgrades if downgrades else "pass"}
"@

[System.IO.File]::WriteAllText("alembic\script.py.mako", $scriptMakoContent, [System.Text.Encoding]::UTF8)

Write-Host " Created alembic/script.py.mako" -ForegroundColor Green

Write-Host "`n All files created successfully!" -ForegroundColor Green
Write-Host "`nNow you can run:" -ForegroundColor Cyan
Write-Host "  alembic revision --autogenerate -m 'Initial migration'" -ForegroundColor Yellow
Write-Host "  alembic upgrade head" -ForegroundColor Yellow