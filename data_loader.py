import json
import os
from datetime import datetime

import psycopg
from dotenv import load_dotenv
from tqdm import tqdm

load_dotenv()

# the path to the extracted file
json_file = "./ml-arxiv-embeddings_1000.json"

# if your credentials are different, place them in your .env file
conn = psycopg.connect(
    dbname=os.getenv("DB_NAME", "hyperdb"),
    user=os.getenv("DB_USER", "hyper"),
    password=os.getenv("DB_PASSWORD", "hyper2026"),
    host=os.getenv("DB_HOST", "localhost"),
    port=os.getenv("DB_PORT", "5432")
)
cursor = conn.cursor()

with open(json_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

inserted = 0
skipped = 0
errors = 0
BATCH_SIZE = 100

for i, entry in enumerate(tqdm(data, desc="Loading papers", unit="paper")):
    try:
        cursor.execute("""
                       INSERT INTO arxiv_papers (id, submitter, authors, title, comments, journal_ref, doi, report_no,
                                                 categories, license, abstract, versions, update_date, authors_parsed,
                                                 embedding)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING
                       """, (
                           entry.get('id'),
                           entry.get('submitter'),
                           entry.get('authors'),
                           entry.get('title'),
                           entry.get('comments'),
                           entry.get('journal-ref'),
                           entry.get('doi'),
                           entry.get('report-no'),
                           entry.get('categories'),
                           entry.get('license'),
                           entry.get('abstract'),
                           json.dumps(entry.get('versions')),
                           datetime.strptime(entry.get('update_date'), '%Y-%m-%d').date() if entry.get(
                               'update_date') else None,
                           json.dumps(entry.get('authors_parsed')),
                           entry.get('embedding')
                       ))
        if cursor.rowcount > 0:
            inserted += 1
        else:
            skipped += 1

        if (i + 1) % BATCH_SIZE == 0:
            conn.commit()

    except Exception as e:
        errors += 1
        tqdm.write(f"Error inserting entry '{entry.get('id')}': {e}")
        conn.rollback()

conn.commit()
cursor.close()
conn.close()

print(f"\nDone! Inserted: {inserted} | Skipped (duplicates): {skipped} | Errors: {errors}")
