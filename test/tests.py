import os

import psycopg
from dotenv import load_dotenv
from hstest import StageTest, CheckResult, dynamic_test

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOLUTION_FILE_PATH = os.path.join(BASE_DIR, "..", "solution.sql")

class RAGTest(StageTest):
    user, password, host, port, dbname = os.getenv("DB_USER", "hyper"), os.getenv("DB_PASSWORD",
                                                                                  "hyper2026"), os.getenv("DB_HOST",
                                                                                                          "localhost"), os.getenv(
        "DB_PORT", "5432"), os.getenv("DB_NAME", "hyperdb")
    conn_string = f"dbname={dbname} user={user} password={password} host={host} port={port}"

    @dynamic_test(time_limit=5000)
    def test1_PostgresConnection(self):

        try:
            conn = psycopg.connect(self.conn_string)
            conn.close()
        except psycopg.OperationalError as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        except psycopg.DatabaseError as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")

        except Exception as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        return CheckResult.correct()

    @dynamic_test
    def test2_ArxivPapersTable(self):
        try:
            conn = psycopg.connect(self.conn_string)
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name='arxiv_papers';")
            count = cursor.fetchone()[0]

            if count == 0:
                return CheckResult.wrong(
                    "Couldn't find the 'arxiv_papers' table. Did you run the table_creation command?")

            cursor.execute("SELECT COUNT(*) FROM arxiv_papers;")
            count = cursor.fetchone()[0]

            if count < 1000:
                return CheckResult.wrong(
                    f"Expected 1000 entries in the 'arxiv_papers' table. Found: {count} rows. Did you load data to the table?")

            cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_name='arxiv_papers';")
            columns = [row[0] for row in cursor.fetchall()]
            required_columns = [
                'id', 'submitter', 'authors', 'title', 'comments', 'journal_ref', 'doi',
                'report_no', 'categories', 'license', 'abstract', 'versions', 'authors_parsed',
                'embedding'
            ]
            for column in required_columns:
                if column not in columns:
                    return CheckResult.wrong(f"The 'arxiv_papers' table does not have a column called '{column}'.")
            conn.close()
        except psycopg.OperationalError as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        except psycopg.DatabaseError as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        except Exception as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        return CheckResult.correct()

    @dynamic_test
    def test3_UserSolutionTest(self):
        try:
            if not os.path.exists(SOLUTION_FILE_PATH):
                return CheckResult.wrong("Could not find 'solution.sql'. Make sure the file exists.")

            with open(SOLUTION_FILE_PATH, "r") as f:
                query = f.read().strip()

            if not query:
                return CheckResult.wrong("'solution.sql' is empty. Write your SQL query there.")

            import re
            words = re.findall(r'\b\w+\b', query.lower())

            if "select" not in query.lower():
                return CheckResult.wrong("Use SELECT statement to select correct columns")
            if 'title' not in query.lower():
                return CheckResult.wrong('Wrong columns selected')
            if 'authors' not in query.lower():
                return CheckResult.wrong('Find the co-author papers using the author and submitter columns')
            if 'submitter' not in query.lower():
                return CheckResult.wrong('Find the co-author papers using the author and submitter columns')
            if 'id' not in query.lower():
                return CheckResult.wrong('Exclude cases where a paper is compared with itself')
            if 'paper_title' not in query.lower() or 'co_author_paper_title' not in query.lower():
                return CheckResult.wrong('Wrong namings of columns')
            if 'join' not in query.lower():
                return CheckResult.wrong("Use JOIN statement for self-join")
            if 'arxiv_papers' not in query.lower():
                return CheckResult.wrong('Wrong table selected')
            if 'order by' not in query.lower():
                return CheckResult.wrong('Use ORDER BY statement to sort rows')
            if 'like' not in query.lower():
                return CheckResult.wrong('Use LIKE statement to find papers of co-authors')
            if 'concat' not in query.lower():
                return CheckResult.wrong('Use CONCAT function for submitter when comparing with authors using LIKE')
            if 'desc' in query.lower():
                return CheckResult.wrong('Sort rows in ascending order')

            occurrences_title = words.count("paper_title")
            occurrences_title_co = words.count("co_author_paper_title")
            occurrences_table = words.count("arxiv_papers")
            occurrences_authors = words.count("authors")
            occurrences_submitter = words.count("submitter")
            occurrences_id = words.count("id")
            occurrences_like = words.count("like")

            if occurrences_title < 2 or occurrences_title_co < 2:
                return CheckResult.wrong('Result must be ordered by paper_title and co_author_paper_title aliases')
            if occurrences_table < 2:
                return CheckResult.wrong('Need to use self-join')
            if occurrences_authors < 1:
                return CheckResult.wrong('Need to compare paper authors with the submitter')
            if occurrences_submitter < 1:
                return CheckResult.wrong('Need to compare paper authors with the submitter')
            if occurrences_id < 2:
                return CheckResult.wrong('Exclude cases where a paper is compared with itself')
            if occurrences_like != 1:
                return CheckResult.wrong('Use one LIKE function to find the co-author papers')

            word_order = ['paper_title', 'co_author_paper_title']
            index = 0
            for word in words:
                if word == word_order[index]:
                    index += 1
                    if index == len(word_order):
                        break
            if index != len(word_order):
                return CheckResult.wrong('Wrong order of columns selected')

            word_order = ['paper_title', 'co_author_paper_title', 'paper_title', 'co_author_paper_title']
            index = 0
            for word in words:
                if word == word_order[index]:
                    index += 1
                    if index == len(word_order):
                        break
            if index != len(word_order):
                return CheckResult.wrong('Order firstly by paper_title and then by co_author_paper_title')

            word_order = ['authors', 'submitter']
            index = 0
            for word in words:
                if word == word_order[index]:
                    index += 1
                    if index == len(word_order):
                        break
            if index != len(word_order):
                return CheckResult.wrong('You should compare authors with submitter in this exact order using LIKE')

            conn = psycopg.connect(self.conn_string)
            cursor = conn.cursor()

            cursor.execute(query)
            rows = cursor.fetchall()
            col_names = [desc[0] for desc in cursor.description]

            expected_columns = ['paper_title', 'co_author_paper_title']
            if col_names != expected_columns:
                conn.close()
                return CheckResult.wrong(
                    f"Expected columns {expected_columns}, but got {col_names}."
                )

            if len(rows) == 0:
                conn.close()
                return CheckResult.wrong("Query returned no rows. Check your query.")

            conn.close()
        except psycopg.OperationalError as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        except psycopg.DatabaseError as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        except Exception as e:
            return CheckResult.wrong(f"Could not connect to the database. Encountered: {e}")
        return CheckResult.correct()

if __name__ == '__main__':
    RAGTest().run_tests()
