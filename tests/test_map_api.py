"""Contrato da API que alimenta o mapa (todas as camadas numa resposta só).

Coordenada errada não dá erro em lugar nenhum: o pino simplesmente aparece no lugar errado. Por isso o teste
confere coordenada por coordenada — e procura o padrão de um bug real, em que todos os postos de uma cidade
ganhavam a mesma coordenada e viravam uma pilha de pinos no centro da cidade.
"""
from __future__ import annotations

from collections import Counter

import pytest

from support.geo import city_center, distance_km
from support.http import get

pytestmark = pytest.mark.api

MAX_KM_FROM_CITY = 100  # folga para município enorme e zona rural; o maior erro real que passou daqui foi de 1.353 km
MIN_MATCHED_CITIES = 0.9  # se poucas cidades casarem com a lista do IBGE, o teste passaria sem ter olhado nada

# Camadas em que dividir o mesmo ponto é legítimo: sedes no mesmo endereço, e clube/evento que só informou a cidade
# (o pino vai para o centro dela, e o mapa abre os pinos em círculo). Comércio com endereço não tem essa desculpa.
CITY_LEVEL_LAYERS = {"sedes", "clubes", "eventos"}
MAX_SAME_SPOT = 3  # mais que isso no mesmo ponto exato, numa camada, é geocodificação caindo no centro da cidade

# Pilhas já conhecidas e reportadas (docs/estudos-de-caso.md, achado A3). Pilha NOVA reprova; se as conhecidas
# forem corrigidas, o teste avisa (XPASS) para tirar daqui.
KNOWN_STACKS = {
    ("oficinas", (-24.18334, -46.78962)),
    ("postos", (-24.18334, -46.78962)),
    ("postos", (-24.17998, -46.78581)),
}


@pytest.fixture(scope="module")
def layers():
    r = get("/api/mapa/pontos")
    assert r.status_code == 200
    assert r.headers.get("content-type", "").startswith("application/json")
    data = r.json()
    assert isinstance(data, dict) and data, "resposta vazia"
    return data


def test_core_layers_present(layers):
    for name in ("clubes", "eventos", "oficinas"):
        assert name in layers, f"camada '{name}' sumiu da resposta"
        assert isinstance(layers[name], list)


def test_every_point_has_valid_coordinates(layers):
    bad = []
    for layer, items in layers.items():
        for item in items:
            lat, lng = item.get("lat"), item.get("lng")
            if not isinstance(lat, (int, float)) or not isinstance(lng, (int, float)):
                bad.append(f"{layer}/{item.get('id')}: lat/lng ausente ({lat}, {lng})")
            elif not (-90 <= lat <= 90 and -180 <= lng <= 180) or (lat == 0 and lng == 0):
                bad.append(f"{layer}/{item.get('id')}: coordenada impossível ({lat}, {lng})")
    assert not bad, "\n".join(bad[:20])


def test_every_pin_is_near_its_own_city(layers):
    """O pino tem que estar perto da cidade que o próprio cadastro informa.

    A versão anterior só perguntava "está dentro do Brasil?", com um retângulo em volta do país. Metade desse
    retângulo é oceano: 5 clubes ficaram no Atlântico e na Venezuela e o teste só acusou 1 (caso 7).
    """
    far, matched, total = [], 0, 0
    for layer, items in layers.items():
        for item in items:
            if not item.get("city"):
                continue
            total += 1
            center = city_center(item["city"], item.get("state"))
            if center is None:  # fora do Brasil, ou cidade escrita de um jeito que o IBGE não reconhece
                continue
            matched += 1
            km = distance_km(center, (item["lat"], item["lng"]))
            if km > MAX_KM_FROM_CITY:
                name = item.get("name") or item.get("title")
                far.append(f"{layer}: {name} — {km:.0f} km de {item['city']}/{item['state']}")
    assert total and matched / total >= MIN_MATCHED_CITIES, f"só {matched} de {total} cidades reconhecidas"
    assert not far, "pinos longe da própria cidade:\n" + "\n".join(far[:20])


def test_no_pin_stacks_from_city_level_geocoding(layers):
    stacks: dict[tuple, int] = {}
    for layer, items in layers.items():
        if layer in CITY_LEVEL_LAYERS:
            continue
        spots = Counter((round(i["lat"], 5), round(i["lng"], 5)) for i in items
                        if isinstance(i.get("lat"), (int, float)) and isinstance(i.get("lng"), (int, float)))
        stacks.update({(layer, spot): n for spot, n in spots.items() if n > MAX_SAME_SPOT})
    new = {k: n for k, n in stacks.items() if k not in KNOWN_STACKS}
    assert not new, "\n".join(f"{layer}: {n} pinos em {spot}" for (layer, spot), n in new.items())
    if stacks:
        pytest.xfail(f"achado A3, ainda aberto: {len(stacks)} pilhas de pinos conhecidas")
