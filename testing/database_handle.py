import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from shared.models import Booking, Studio, Equipment


def clear_table(table_class):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    DATABASE_URL = "postgresql://booking_user:booking_pass@localhost:5432/booking_db"
    
    engine = create_engine(DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        table_name = table_class.__tablename__
        count = session.query(table_class).count()
        session.query(table_class).delete()
        session.commit()
        print(f"Deleted {count} rows from {table_name}")
    except Exception as e:
        session.rollback()
        print(f"Error: {e}")
    finally:
        session.close()


if __name__ == "__main__":
    if sys.argv[1] == "all":
        clear_table(Booking)
        clear_table(Studio)
        clear_table(Equipment)
    elif sys.argv[1] == "bookings":
        clear_table(Booking)
    elif sys.argv[1] == "studios":
        clear_table(Studio)
    elif sys.argv[1] == "equipment":
        clear_table(Equipment)
    else:
        print("Usage: python database_handle.py [all|bookings|studios|equipment]")