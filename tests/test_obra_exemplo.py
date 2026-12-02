from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from tests.api_isolada import ApiComBancoIsolado


class ObraExemploTest(ApiComBancoIsolado):
    rota = "/api/obras/exemplos/balsas"

    def abrir(self):
        resposta = self.client.post(self.rota)
        self.assertEqual(resposta.status_code, 200, resposta.text)
        return resposta.json()["id"]

    def test_cadastros_e_vinte_pares_calculaveis(self):
        self.entrar(1)
        base = f"/api/obras/{self.abrir()}"
        sondagens = self.client.get(base + "/sondagens").json()
        estacas = self.client.get(base + "/estacas").json()
        self.assertEqual([len(s["leituras"]) for s in sondagens], [19, 18, 14, 14, 14])
        self.assertEqual(sondagens[0]["leituras"][0]["cota"], 253.485)
        self.assertEqual([e["capacidadeEstruturalTf"] for e in estacas], [80, 80, 86.49539, 79.287441])
        for e in estacas:
            for s in sondagens:
                resposta = self.client.post(base + f"/estacas/{e['id']}/carga-admissivel", json={"sondagemId": s["id"]})
                self.assertEqual(resposta.status_code, 200, resposta.text)
                self.assertTrue(resposta.json()["curva"])

    def test_copia_privada_persiste_edicoes_e_pode_ser_recriada(self):
        self.assertEqual(self.client.post(self.rota).status_code, 401)
        self.entrar(1)
        id1 = self.abrir()
        self.assertEqual(self.client.patch(f"/api/obras/{id1}", json={"nome": "Minha cópia"}).status_code, 200)
        reaberta = self.client.post(self.rota).json()
        self.assertEqual((reaberta["id"], reaberta["nome"]), (id1, "Minha cópia"))
        self.entrar(2)
        self.assertNotEqual(self.abrir(), id1)
        self.assertEqual(self.client.get(f"/api/obras/{id1}").status_code, 404)
        self.entrar(1)
        self.assertEqual(self.client.delete(f"/api/obras/{id1}").status_code, 200)
        self.assertEqual(self.client.post(self.rota).json()["nome"], "Obra de Referência — Balsas")

    def test_falha_reverte_obra_e_permite_nova_tentativa(self):
        self.entrar(1)
        with patch("app.services.obra_exemplo_service.aplicar_payload_sondagem", side_effect=SQLAlchemyError("teste")):
            self.assertEqual(self.client.post(self.rota).status_code, 500)
        self.assertEqual(self.client.get("/api/obras").json(), [])
        self.abrir()
