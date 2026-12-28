"""Gera terraform/build/coletor.zip com o código das duas Lambdas. Rodar antes do terraform plan/test.

O zip sai igual byte a byte se o código não mudou, então o Terraform não republica a função à toa.
"""
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def empacota(destino=AQUI / "terraform" / "build" / "coletor.zip"):
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for arq in sorted((AQUI / "coletor").glob("*.py")):
            info = zipfile.ZipInfo(arq.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, arq.read_bytes().replace(b"\r\n", b"\n"))
    return destino


if __name__ == "__main__":
    print(empacota())
