from pathlib import Path
from contextlib import closing
import sqlite3
ROOT=Path(__file__).resolve().parent
def run(root=ROOT):
    root=Path(root).resolve();db=root/'output/fin360_m6.sqlite';sql=(root/'sql/queries.sql').read_text(encoding='utf-8');queries=[x.strip() for x in sql.split(';') if x.strip()];results=[]
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
        for q in queries:
            cur=conn.execute(q);results.append(q+'\n'+' | '.join(x[0] for x in cur.description)+'\n'+'\n'.join(' | '.join(str(v) for v in row) for row in cur.fetchall()))
    (root/'output/sql_results.txt').write_text('\n\n'.join(results),encoding='utf-8');print(f'PASS: {len(queries)} SQL reports');return results
if __name__=='__main__':run()
