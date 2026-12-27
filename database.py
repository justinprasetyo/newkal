import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from datetime import date, datetime, timedelta
from dotenv import load_dotenv
from contextlib import contextmanager
import os
from errors import NotFound, Invalid

load_dotenv()
DATABASE_URL = os.environ["DATABASE_URL"]
levels = ['Beginner', 'Washed', 'Intermediate', 'Advanced', 'Mastered']
intervals = [0, 1, 3, 7, 16, 35, 70, 180, 365]

connection_pool = psycopg2.pool.ThreadedConnectionPool(
    2, 10, DATABASE_URL,
    keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=5,
)

@contextmanager
def get_db():
    #return psycopg2.connect(DATABASE_URL) #(if no pool)
    conn = None
    for _ in range(3): #loop in case the next conn is still bad (limit to 3 times)
        conn = connection_pool.getconn()
        try:
            conn.cursor().execute("SELECT 1")
            break
        except (psycopg2.OperationalError, psycopg2.InterfaceError):
            connection_pool.putconn(conn, close=True)
    else:
        raise RuntimeError("couldn't get a working DB connection")
    
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        connection_pool.putconn(conn)

def init_db(): #initialize table on startup
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );
        """)
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS topics (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                created_at DATE NOT NULL DEFAULT CURRENT_DATE,
                interval_step INTEGER NOT NULL DEFAULT 0,
                next_review DATE NOT NULL DEFAULT CURRENT_DATE,
                level TEXT NOT NULL,
                review_log JSONB NOT NULL DEFAULT '[]'::jsonb,
                end_date DATE
                user_id INTEGER REFERENCES users(id)
            );
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS daily_log (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                created_at DATE NOT NULL DEFAULT CURRENT_DATE,
                description TEXT NOT NULL,
                user_id INTEGER REFERENCES users(id)
            );
        """)

        conn.commit()

def formatDates(obj):
    if 'created_at' in obj:
        obj['created_at'] = obj['created_at'].isoformat()

    if 'next_review' in obj:
        obj['next_review'] = obj['next_review'].isoformat()

    if 'end_date' in obj and obj['end_date'] is not None:
        obj['end_date'] = obj['end_date'].isoformat()

def create_topic(user_id, topic_obj):
    if len(topic_obj['name']) > 60: raise Invalid("Topic name is too long.")
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            INSERT INTO topics (name, progress, created_at, interval_step, next_review, level, review_log, user_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            topic_obj['name'], topic_obj['progress'], topic_obj['created_at'], topic_obj['interval_step'],
            topic_obj['next_review'], topic_obj['level'], topic_obj['review_log'], user_id
        ))
        conn.commit()

def edit_topic_end_date(user_id, topic_id, new_date):
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            UPDATE topics
            SET end_date = %s
            WHERE id = %s AND user_id = %s
        """, (
            new_date, topic_id, user_id
        ))
        conn.commit()
    return new_date.isoformat() if new_date is not None else None

def get_topicById(user_id, id):
    with get_db() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT id, name, progress, created_at, interval_step, next_review, level, review_log, end_date
            FROM topics
            WHERE id = %s AND user_id = %s
        """, (
            id, user_id
        ))

        topic = cur.fetchone()
        if topic is None: 
            raise NotFound("Topic is not found.")
        dict_topic = dict(topic)
        formatDates(dict_topic)
        return dict_topic

def get_alltopics(user_id):
    with get_db() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT id, name, progress, created_at, interval_step, next_review, level, review_log, end_date
            FROM topics
            WHERE user_id = %s
            ORDER BY next_review
        """, (
            user_id,
        ))

        rows = cur.fetchall()
        arr = []
        for row in rows:
            formatDates(row)
            arr.append(dict(row))
        return arr

def load_topics(user_id):
    arr = get_alltopics(user_id)
    all_reviewsByDate = {}
    for obj in arr:
        print(obj)
        for review in obj['review_log']:
            if 'date' in review: #date is the next review date
                if obj['end_date'] is not None and review['date'] > obj['end_date']: continue
                if review['date'] in all_reviewsByDate:
                    all_reviewsByDate[review['date']].append(obj)
                else:
                    all_reviewsByDate[review['date']] = [obj]

    for obj in arr:
        if str(obj['created_at']) in all_reviewsByDate:
            all_reviewsByDate[str(obj['created_at'])].append(obj)
        else:
            all_reviewsByDate[str(obj['created_at'])] = [obj]
    return all_reviewsByDate

def delete_topicById(user_id, id):
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            DELETE FROM topics
            WHERE id = %s AND user_id = %s
        """, (
            id, user_id,
        ))
        print(f"DELETED {id}")
        conn.commit()

def delete_alltopics(user_id):
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("""
            DELETE FROM topics
            WHERE user_id = %s
        """, (
            user_id,
        ))
        conn.commit()

if __name__ == "__main__":
    init_db()