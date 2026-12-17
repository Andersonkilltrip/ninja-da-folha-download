"""Retenção do Ninja da Folha. Sem --aplicar, somente consulta."""
import argparse
import hashlib
import urllib.request
import json
import re
import subprocess
import time

PUBLICO = "Andersonkilltrip/ninja-da-folha-download"
VERSAO = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+")


def api(repo, path, *args):
    result = subprocess.check_output(["gh", "api", f"repos/{repo}/{path}", *args])
    return json.loads(result) if result else None


def listar(repo, path, campo=None):
    registros = []
    for pagina in range(1, 101):
        resposta = api(repo, f"{path}?per_page=100&page={pagina}")
        itens = resposta[campo] if campo else resposta
        registros.extend(itens)
        if len(itens) < 100:
            return registros
    raise RuntimeError("Inventário excedeu o limite seguro")


def validar(release):
    versao = release["tag_name"][1:]
    nomes = {"atualizacao.json", f"NinjaDaFolha-{versao}.pck", f"NinjaDaFolha-Setup-{versao}.exe"}
    ativos = release["assets"]
    if (release["draft"] or release["prerelease"] or len(ativos) != 3
            or {a["name"] for a in ativos} != nomes
            or not all(a["size"] > 0 and a["state"] == "uploaded" and
                       re.fullmatch("sha256:[0-9a-f]{64}", a.get("digest") or "") for a in ativos)):
        raise RuntimeError(f"Release incompleta ou inesperada: {versao}")


def antigas(releases, latest):
    oficiais = sorted((r for r in releases if not r["draft"] and not r["prerelease"]
                       and VERSAO.fullmatch(r["tag_name"])), key=lambda r: r["published_at"], reverse=True)
    if not oficiais or oficiais[0]["id"] != latest["id"]:
        raise RuntimeError("Latest divergente. Retenção suspensa para preservar a recuperação.")
    for release in oficiais[:3]:
        validar(release)
        print("Manter", release["tag_name"])
    return oficiais[3:]


def verificar_downloads(latest):
    for ativo in latest["assets"]:
        url = f"https://github.com/{PUBLICO}/releases/latest/download/{ativo['name']}"
        digest = hashlib.sha256()
        with urllib.request.urlopen(url, timeout=90) as arq:
            for bloco in iter(lambda: arq.read(1024 * 1024), b""):
                digest.update(bloco)
        if "sha256:" + digest.hexdigest() != ativo["digest"]:
            raise RuntimeError("Download divergente. Limpeza cancelada.")


def limpar(aplicar):
    latest = api(PUBLICO, "releases/latest")
    remover = antigas(listar(PUBLICO, "releases"), latest)
    print(len(remover), "versões elegíveis", "(simulação)" if not aplicar else "")
    if aplicar and remover:
        verificar_downloads(latest)
    for item in remover:
        print(item["tag_name"])
        if not aplicar:
            continue
        endpoint = f"releases/{item['id']}"
        atual = api(PUBLICO, endpoint)
        validar(atual)
        if (atual["updated_at"] != item["updated_at"] or atual["tag_name"] != item["tag_name"]
                or api(PUBLICO, "releases/latest")["id"] != latest["id"]):
            raise RuntimeError("Publicação concorrente")
        api(PUBLICO, endpoint, "-X", "DELETE")
        time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--aplicar", action="store_true")
    limpar(parser.parse_args().aplicar)
