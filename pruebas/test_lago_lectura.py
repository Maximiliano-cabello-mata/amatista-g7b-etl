"""Pruebas unitarias de Lago.subir_jsonl_gz y Lago.leer_jsonl_gz (sin requerir Azurite)."""
import gzip
import json

from g7b_lago.lago import Lago


class _DescargaFalsa:
    def __init__(self, datos):
        self._datos = datos

    def readall(self):
        return self._datos


class _ContenedorFalso:
    def __init__(self):
        self.blobs = {}
        self.ajustes = {}

    def upload_blob(self, ruta, datos, overwrite=False, content_settings=None, metadata=None):
        self.blobs[ruta] = datos
        self.ajustes[ruta] = content_settings

    def download_blob(self, ruta):
        return _DescargaFalsa(self.blobs[ruta])


def test_subir_jsonl_gz_sin_content_encoding_gzip():
    """subir_jsonl_gz guarda binario application/gzip sin Content-Encoding para evitar truncamiento del SDK."""
    cont = _ContenedorFalso()
    lago = Lago(cont)
    ruta = "bronce/zyte/paginas/2026-12-03/prueba.jsonl.gz"

    subido, cantidad = lago.subir_jsonl_gz(ruta, [{"a": 1}, {"b": "hola\u2028mundo"}])

    assert subido is True
    assert cantidad == 2
    assert cont.ajustes[ruta].content_type == "application/gzip"
    assert cont.ajustes[ruta].content_encoding is None
    assert cont.blobs[ruta][:2] == b"\x1f\x8b"
    assert lago.leer_jsonl_gz(ruta) == [{"a": 1}, {"b": "hola\u2028mundo"}]


def test_leer_jsonl_gz_tolera_linea_truncada(capsys):
    """Una línea JSON truncada se registra en stderr y se omite sin abortar el resto del archivo."""
    cont = _ContenedorFalso()
    lago = Lago(cont)
    ruta = "bronce/zyte/paginas/2026-12-03/883618-3-13.jsonl.gz"
    contenido = (
        json.dumps({"id": 1, "texto": "valido"}) + "\n"
        + '{"id": 2, "texto": "cadena truncada sin cerrar\n'
        + json.dumps({"id": 3, "texto": "despues"}) + "\n"
    ).encode("utf-8")
    cont.blobs[ruta] = gzip.compress(contenido)

    registros = lago.leer_jsonl_gz(ruta)
    err = capsys.readouterr().err

    assert registros == [{"id": 1, "texto": "valido"}, {"id": 3, "texto": "despues"}]
    assert ruta in err
    assert ":2:" in err


def test_leer_jsonl_gz_acepta_blob_ya_descomprimido():
    """Compatibilidad con blobs antiguos que Azure/requests ya entregó descomprimidos."""
    cont = _ContenedorFalso()
    lago = Lago(cont)
    ruta = "bronce/zyte/paginas/2026-12-03/legacy.jsonl.gz"
    cont.blobs[ruta] = (json.dumps({"ok": True}) + "\n").encode("utf-8")

    assert lago.leer_jsonl_gz(ruta) == [{"ok": True}]
