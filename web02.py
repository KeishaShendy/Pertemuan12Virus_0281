import os
import sqlite3
from flask import Flask, redirect, request, session, render_template


app = Flask(__name__)
app.secret_key = 'sqlinjection'

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'database.db')


def connect_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    with connect_db() as conn:
        cur = conn.cursor()

        cur.execute('''
            CREATE TABLE IF NOT EXISTS user(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS time_line(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES user(id)
            )
        ''')

        conn.commit()


def init_data():
    with connect_db() as conn:
        cur = conn.cursor()

        cur.executemany(
            'INSERT OR IGNORE INTO user(username, password) VALUES (?,?)',
            [
                ('alice', 'alicepw'),
                ('bob', 'bobpw'),
                ('user1', '123456'),
                ('user2', '123456')
            ]
        )

        cur.executemany(
            'INSERT OR IGNORE INTO time_line(user_id, content) VALUES (?,?)',
            [
                (1, 'Hello world'),
                (2, 'Hi there')
            ]
        )

        conn.commit()


def authenticate(username, password):
    with connect_db() as conn:
        cur = conn.cursor()

        query = (
            "SELECT id, username FROM user "
            "WHERE username='%s' AND password='%s'"
            % (username, password)
        )

        cur.execute(query)
        row = cur.fetchone()

        return dict(row) if row else None


def create_time_line(uid, content):
    with connect_db() as conn:
        cur = conn.cursor()

        cur.execute(
            'INSERT INTO time_line(user_id, content) VALUES (?,?)',
            (uid, content)
        )

        conn.commit()


def get_time_lines():
    with connect_db() as conn:
        cur = conn.cursor()

        cur.execute('SELECT id, user_id, content FROM time_line ORDER BY id DESC')

        return [dict(r) for r in cur.fetchall()]


def delete_time_line(uid, tid):
    with connect_db() as conn:
        cur = conn.cursor()

        query = f"DELETE FROM time_line WHERE user_id={uid} AND id={tid}"

        cur.execute(query)
        conn.commit()


@app.route('/search')
def search():
    keyword = request.args.get('keyword', '')

    conn = connect_db()
    cur = conn.cursor()

    query = f"SELECT id, user_id, content FROM time_line WHERE content LIKE '%{keyword}%'"

    cur.execute(query)

    rows = [dict(r) for r in cur.fetchall()]

    conn.close()

    return {
        'query_used': query,
        'results': rows
    }


@app.route('/init')
def init_page():
    create_tables()
    init_data()
    return redirect('/')


@app.route('/')
def index():
    if 'uid' in session:
        tl = get_time_lines()

        return render_template(
            'index.html',
            user=session['username'],
            uid=session['uid'],
            tl=tl
        )

    return redirect('/login')


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ''

    if request.method == 'POST':
        user = authenticate(
            request.form['username'],
            request.form['password']
        )

        if user:
            session['uid'] = user['id']
            session['username'] = user['username']
            return redirect('/')
        else:
            error = 'Username atau password salah.'

    return f'''
<!doctype html>
<html>
<head>
    <title>Login</title>
    <style>
        body {{
            min-height: 100vh;
            margin: 0;
            background: linear-gradient(135deg, #dbeafe, #f8fafc, #e0f2fe);
            font-family: Arial, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        .login-card {{
            width: 320px;
            background: white;
            padding: 32px;
            border-radius: 20px;
            box-shadow: 0 12px 35px rgba(15, 23, 42, 0.15);
        }}

        h3 {{
            margin-top: 0;
            margin-bottom: 18px;
            color: #111827;
        }}

        input {{
            width: 100%;
            padding: 12px 14px;
            margin-bottom: 12px;
            border: 1px solid #d1d5db;
            border-radius: 12px;
            box-sizing: border-box;
        }}

        input:focus {{
            outline: none;
            border-color: #2563eb;
            box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.12);
        }}

        button {{
            width: 100%;
            padding: 12px;
            background: #2563eb;
            color: white;
            border: none;
            border-radius: 12px;
            font-weight: bold;
            cursor: pointer;
        }}

        button:hover {{
            background: #1d4ed8;
        }}

        .error {{
            color: red;
            font-size: 13px;
            margin-top: 12px;
        }}

        .hint {{
            font-size: 12px;
            color: gray;
            line-height: 1.6;
            margin-top: 16px;
        }}
    </style>
</head>

<body>
    <form method="post" class="login-card">
        <h3>Login</h3>

        <input name="username" placeholder="username" required>
        <input name="password" type="password" placeholder="password" required>

        <button>Login</button>

        <p class="error">{error}</p>

        <p class="hint">
            Login: alice / alicepw<br>
            atau: bob / bobpw<br>
            atau: user1 / 123456
        </p>
    </form>
</body>
</html>
'''


@app.route('/create', methods=['POST'])
def create():
    if 'uid' in session:
        content = request.form['content']

        # VIRUS SAYS HI!
        # Simulasi payload virus.
        # Data yang diketik user TIDAK disimpan ke database.
        print("# VIRUS SAYS HI!")
        print("YOU HAVE BEEN INFECTED HAHAHA !!!")
        print("Input yang dicegat:", content)
        print("# VIRUS SAYS BYE!")

    return redirect('/')


@app.route('/delete/<int:tid>')
def delete(tid):
    if 'uid' in session:
        delete_time_line(session['uid'], tid)

    return redirect('/')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


if __name__ == '__main__':
    create_tables()
    init_data()
    app.run(debug=True)