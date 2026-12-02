"""Gera uma imagem no Gemini e salva em posts/gemini/.

Usado pela Action "Gerar imagem no Gemini". A chave vem do secret GEMINI_API_KEY.
Regras da marca: sem pessoas, sem texto escrito, sem logotipos.
"""
import base64, json, os, re, sys, unicodedata, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

MODELO = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash-image")
ESTILO = (". Estilo fotográfico realista e limpo, boa luz, tons de rosa (#D81B60) e cores claras, "
          "sem texto escrito, sem letras, sem logotipos, sem marcas e sem pessoas.")

def slug(s):
    s = unicodedata.normalize("NFD", s or "imagem").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "imagem"

def main():
    chave = os.environ.get("GEMINI_API_KEY")
    if not chave:
        sys.exit("Falta o secret GEMINI_API_KEY no repositório.")
    prompt, nome, formato = os.environ["PROMPT"], os.environ.get("NOME", ""), os.environ.get("FORMATO") or "4:5"
    corpo = {"contents": [{"parts": [{"text": prompt + ESTILO}]}],
             "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": formato}}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent",
        data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": chave})
    try:
        resp = json.load(urllib.request.urlopen(req, timeout=180))
    except urllib.error.HTTPError as e:
        sys.exit(f"Erro do Gemini {e.code}: {e.read().decode()[:800]}")
    partes = (resp.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    img = next((p.get("inlineData") or p.get("inline_data") for p in partes if p.get("inlineData") or p.get("inline_data")), None)
    if not img:
        sys.exit("O Gemini não devolveu imagem: " + json.dumps(resp)[:800])
    ext = "jpg" if "jpeg" in (img.get("mimeType") or img.get("mime_type") or "") else "png"
    agora = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y%m%d-%H%M%S")
    caminho = f"posts/gemini/{agora}-{slug(nome or prompt[:40])}.{ext}"
    os.makedirs("posts/gemini", exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(base64.b64decode(img["data"]))
    url = f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY','osvaldojssr/rotinaleve-posts')}/main/{caminho}"
    print(f"Imagem salva: {caminho}\nLink: {url}")
    with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a") as s:
        s.write(f"### Imagem gerada\n\n`{caminho}`\n\n{url}\n\n![imagem]({url})\n")
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as o:
        o.write(f"caminho={caminho}\nurl={url}\n")

if __name__ == "__main__":
    main()
