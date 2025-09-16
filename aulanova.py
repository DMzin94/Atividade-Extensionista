"""
Single-file Flask app: app.py
Funcionalidade:
- Páginas por quadra (512, 510, 508)
- Post simples com dia, horário, local e texto
- Listagem e filtro por quadra
- Banco SQLite embutido (arquivo 'data.db')
- Estilo em tons de verde (CSS embutido)

Como usar: python app.py -> abrir http://127.0.0.1:5000
"""
from flask import Flask, g, render_template_string, request, redirect, url_for
import sqlite3
import os
from datetime import datetime

DB_PATH = 'data.db'
QUADRAS = ["512", "510", "508"]

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mudar_para_uma_chave_secreta_em_producao'

# ---------- DB helpers ----------
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    if not os.path.exists(DB_PATH):
        db = sqlite3.connect(DB_PATH)
        cur = db.cursor()
        cur.execute('''
            CREATE TABLE posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quadra TEXT NOT NULL,
                autor TEXT,
                dia_coleta TEXT,
                horario TEXT,
                local TEXT,
                mensagem TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')
        db.commit()
        db.close()

# ---------- Templates ----------
BASE = '''
<!doctype html>
<html lang="pt-br">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Coleta Samambaia - Quadras</title>
  <style>
    :root{--verde-escuro:#0b6b33;--verde:#2ea044;--verde-claro:#e9f6ec;--bg:#f6fff8}
    body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial; background:var(--bg); color:#033; margin:0}
    header{background:linear-gradient(90deg,var(--verde-escuro),var(--verde)); color:white; padding:1.1rem}
    .container{max-width:980px;margin:1.2rem auto;padding:1rem}
    .quadras{display:flex;gap:.6rem;margin-bottom:1rem}
    .quadra{background:white;border-radius:.6rem;padding:.6rem .9rem;box-shadow:0 1px 4px rgba(0,0,0,.06)}
    a.quadra-link{display:block;text-decoration:none;color:var(--verde-escuro);font-weight:600}
    .card{background:white;padding:1rem;border-radius:.6rem;box-shadow:0 2px 8px rgba(0,0,0,.06);margin-bottom:1rem}
    form .row{display:flex;gap:.6rem;flex-wrap:wrap}
    input,select,textarea{padding:.5rem;border:1px solid #dfe; border-radius:.45rem;width:100%;box-sizing:border-box}
    button.primary{background:var(--verde-escuro);color:white;padding:.6rem .9rem;border-radius:.45rem;border:0}
    .post-meta{font-size:.85rem;color:#47614a}
    .post{border-left:4px solid var(--verde);padding:.8rem;margin-bottom:.7rem;background:linear-gradient(180deg, rgba(46,160,68,0.03), transparent)}
    .muted{color:#6b8a6a;font-size:.9rem}
    footer{padding:1rem;text-align:center;color:#3a5a44}
  </style>
</head>
<body>
  <header>
    <div class="container">
      <h1>Coleta Samambaia — Comunidade de Quadras</h1>
      <p class="muted">Troque informações sobre dias, horários e locais de coleta — quadras: 512, 510, 508</p>
    </div>
  </header>
  <main class="container">
    {% block content %}{% endblock %}
  </main>
  <footer>
    <small>Projetado para comunicação comunitária — mantenha informações precisas e respeite a vizinhança.</small>
  </footer>
</body>
</html>
'''

INDEX = '''
{% extends 'base' %}
{% block content %}
  <div class="quadras">
    {% for q in quadras %}
      <div class="quadra card">
        <a class="quadra-link" href="{{ url_for('view_quadra', quadra=q) }}">Quadra {{ q }}</a>
        <div class="muted">Filtrar e postar informações locais</div>
      </div>
    {% endfor %}
  </div>

  <div class="card">
    <h3>Publicar nova informação</h3>
    <form method="post" action="{{ url_for('post') }}">
      <div class="row">
        <div style="flex:1 1 140px">
          <label>Quadra</label>
          <select name="quadra" required>
            {% for q in quadras %}
              <option value="{{ q }}">{{ q }}</option>
            {% endfor %}
          </select>
        </div>
        <div style="flex:1 1 140px">
          <label>Dia da coleta</label>
          <input name="dia_coleta" placeholder="Ex: Segundas" />
        </div>
        <div style="flex:1 1 140px">
          <label>Horário</label>
          <input name="horario" placeholder="Ex: 08:00 - 12:00" />
        </div>
      </div>
      <div style="margin-top:.6rem">
        <label>Local (ponto de referência)</label>
        <input name="local" placeholder="Ex: Praça central / Rua A" />
      </div>
      <div style="margin-top:.6rem">
        <label>Autor (opcional)</label>
        <input name="autor" placeholder="Seu nome ou apelido" />
      </div>
      <div style="margin-top:.6rem">
        <label>Mensagem</label>
        <textarea name="mensagem" rows="3" required placeholder="Informações, dúvidas, avisos..."></textarea>
      </div>
      <div style="margin-top:.6rem">
        <button class="primary" type="submit">Publicar</button>
      </div>
    </form>
  </div>

  <div class="card">
    <h3>Últimas postagens</h3>
    {% for p in posts %}
      <article class="post">
        <div class="post-meta">Quadra {{ p.quadra }} — {{ p.dia_coleta or '—' }} • {{ p.horario or '—' }} — {{ p.local or '' }}</div>
        <p>{{ p.mensagem }}</p>
        <div class="muted">por {{ p.autor or 'Anônimo' }} • {{ p.created_at }}</div>
      </article>
    {% else %}
      <p class="muted">Nenhuma postagem ainda. Seja a primeira pessoa a compartilhar informações úteis!</p>
    {% endfor %}
  </div>
{% endblock %}
'''

QUADRA_PAGE = '''
{% extends 'base' %}
{% block content %}
  <div class="card">
    <a href="{{ url_for('index') }}">← Voltar</a>
    <h2>Quadra {{ quadra }}</h2>
    <p class="muted">Filtrando postagens apenas para a quadra {{ quadra }}</p>
  </div>

  <div class="card">
    <h3>Postagens — Quadra {{ quadra }}</h3>
    {% for p in posts %}
      <article class="post">
        <div class="post-meta">{{ p.dia_coleta or '—' }} • {{ p.horario or '—' }} — {{ p.local or '' }}</div>
        <p>{{ p.mensagem }}</p>
        <div class="muted">por {{ p.autor or 'Anônimo' }} • {{ p.created_at }}</div>
      </article>
    {% else %}
      <p class="muted">Nenhuma postagem para esta quadra ainda.</p>
    {% endfor %}
  </div>
{% endblock %}
'''

# Register template strings with Flask's template loader
from jinja2 import DictLoader
app.jinja_loader = DictLoader({
    'base': BASE,
    'index.html': INDEX,
    'quadra.html': QUADRA_PAGE
})

# ---------- Routes ----------
@app.route('/')
def index():
    db = get_db()
    cur = db.execute('SELECT * FROM posts ORDER BY id DESC LIMIT 50')
    posts = cur.fetchall()
    return render_template_string(app.jinja_loader.get_source(app.jinja_env, 'index.html')[0],
                                  quadras=QUADRAS, posts=posts)

@app.route('/quadra/<quadra>')
def view_quadra(quadra):
    if quadra not in QUADRAS:
        return redirect(url_for('index'))
    db = get_db()
    cur = db.execute('SELECT * FROM posts WHERE quadra=? ORDER BY id DESC', (quadra,))
    posts = cur.fetchall()
    return render_template_string(app.jinja_loader.get_source(app.jinja_env, 'quadra.html')[0],
                                  quadra=quadra, posts=posts)

@app.route('/post', methods=['POST'])
def post():
    quadra = request.form.get('quadra')
    autor = request.form.get('autor')
    dia_coleta = request.form.get('dia_coleta')
    horario = request.form.get('horario')
    local = request.form.get('local')
    mensagem = request.form.get('mensagem')

    if not mensagem or quadra not in QUADRAS:
        return redirect(url_for('index'))

    created_at = datetime.now().strftime('%Y-%m-%d %H:%M')
    db = get_db()
    db.execute('INSERT INTO posts (quadra, autor, dia_coleta, horario, local, mensagem, created_at) VALUES (?,?,?,?,?,?,?)',
               (quadra, autor, dia_coleta, horario, local, mensagem, created_at))
    db.commit()
    return redirect(url_for('view_quadra', quadra=quadra))

# ---------- Entrypoint ----------
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
