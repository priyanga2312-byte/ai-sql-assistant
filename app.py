from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3, json, os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = FastAPI()

class QueryRequest(BaseModel):
    question: str

SCHEMA = """
customers(id, name, email, city, created_at)
products(id, name, category, price)
orders(id, customer_id, product_id, quantity, order_date)
"""

def generate_sql(question):
    prompt = f"""Convert the question to a READ-ONLY SQLite query.
Schema:
{SCHEMA}
Question: {question}
Return only SQL."""
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"user","content":prompt}]
    )
    return resp.choices[0].message.content.strip()

def is_safe(sql):
    blocked = ["DELETE","UPDATE","INSERT","DROP","ALTER","TRUNCATE","ATTACH"]
    return not any(x in sql.upper() for x in blocked)

def execute_query(sql):
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/query")
def query(req: QueryRequest):
    sql = generate_sql(req.question)
    if not is_safe(sql):
        return {"error":"Unsafe query detected"}
    results = execute_query(sql)
    return {
        "sql": sql,
        "results": results,
        "explanation": f"Query returned {len(results)} row(s)."
    }
