from sqlalchemy import create_engine

db_url = "postgresql://postgres:017807272@localhost:5432/day23"

engine = create_engine(db_url)