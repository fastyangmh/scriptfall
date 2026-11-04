"""Reusable setup and drivers for persistence tests."""
from sqlalchemy import create_engine
from scriptfall.persistence import migrations
from scriptfall.persistence.mappers import now
from scriptfall.persistence.models import SchemaVersion


IDENTITY = '00000000-0000-4000-8000-000000000001'


def older_database(path):
    engine = create_engine(f'sqlite:///{path}')
    with engine.begin() as connection:
        SchemaVersion.__table__.create(connection)
        connection.execute(SchemaVersion.__table__.insert().values(id=1, version=1))
        migrations.version_one(connection)
        timestamp = now()
        connection.execute(migrations.Character.__table__.insert().values(id=IDENTITY, name='Old', class_id='warrior',
            created_at=timestamp, last_played_at=timestamp, seed=7, entered_runs=0, completed_runs=0))
    engine.dispose()
