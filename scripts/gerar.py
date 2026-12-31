"""Lê legendas/ e grava filmes.json com dados do TMDB."""
import json, os, re, subprocess, urllib.parse, urllib.request

KEY = os.environ["TMDB_API_KEY"]
BR = {"G": "L", "PG": "10", "PG-13": "12", "R": "16", "NC-17": "18"}

def api(caminho, **q):
    q.update(api_key=KEY, language="pt-BR")
    url = f"https://api.themoviedb.org/3/{caminho}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)

def buscar(nome):
    m = re.match(r"(.+)[._ ]((?:19|20)\d\d)", nome)
    if not m:
        return {}
    res = api("search/movie", query=re.sub(r"[._]+", " ", m[1]), year=m[2])["results"]
    if not res:
        return {}
    d = api(f"movie/{res[0]['id']}", append_to_response="credits,release_dates")
    certs = {p["iso_3166_1"]: next((x["certification"] for x in p["release_dates"] if x["certification"]), "")
             for p in d["release_dates"]["results"]}
    t = d.get("runtime") or 0
    info = {
        "titulo": d["title"] if d["original_language"] == "pt" else d["original_title"] if d["original_language"] == "en" else d["title"],
        "sinopse": d.get("overview", ""),
        "diretor": ", ".join(p["name"] for p in d["credits"]["crew"] if p["job"] == "Director"),
        "duracao": f"{t // 60}h {t % 60}min" if t else "",
        "nota": f"{round(d['vote_average'] * 10)}%" if d.get("vote_count") else "",
        "classificacao": certs.get("BR") or BR.get(certs.get("US"), ""),
        "tags": [g["name"] for g in d["genres"]][:3],
        "poster": f"https://image.tmdb.org/t/p/w600_and_h900_face{d['poster_path']}" if d.get("poster_path") else "",
    }
    return {k: v for k, v in info.items() if v}

try:
    with open("filmes.json", encoding="utf-8") as f:
        antigo = json.load(f)
except FileNotFoundError:
    antigo = {}

novo = {}
for nome in sorted(os.listdir("legendas")):
    if not nome.lower().endswith((".zip", ".srt")):
        continue
    dados = antigo.get(nome, {})
    if "sinopse" not in dados:
        try:
            dados.update(buscar(nome))
        except Exception as e:
            print("Falha em", nome, type(e).__name__)
    datas = subprocess.run(["git", "log", "--diff-filter=A", "--format=%ct", "--", f"legendas/{nome}"],
                           capture_output=True, text=True).stdout.split()
    dados["adicionado"] = int(datas[-1]) if datas else 0
    dados["bytes"] = os.path.getsize(f"legendas/{nome}")
    novo[nome] = dados

with open("filmes.json", "w", encoding="utf-8") as f:
    json.dump(novo, f, ensure_ascii=False, indent=1)
