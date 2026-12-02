import csv
import json
from decimal import Decimal
from pathlib import Path

from tests.api_isolada import ApiComBancoIsolado

from app.calculos.carga_admissivel import EstacaCalculo, LeituraSPT, calcular_carga_admissivel
from app.calculos.coeficientes_estacas import SOLOS, chave_solo
from app.schemas.carga_admissivel import OpcoesCargaAdmissivel


REFERENCIA = Path(__file__).parent / "referencias" / "carga_admissivel_v1"
METODOS = ("decourtQuaresma", "aokiVelloso")
TOLERANCIA = {"kN": 1e-6, "tf": 1e-7}
UNIDADES = {
    "nsptPonta": "golpes",
    "resistenciaLateralKn": "kN",
    "resistenciaPontaKn": "kN",
    "resistenciaRupturaKn": "kN",
    "cargaAdmissivelGlobalKn": "kN",
    "cargaAdmissivelParcialKn": "kN",
    "cargaAdmissivelGeotecnicaKn": "kN",
    "cargaAdmissivelFinalKn": "kN",
    "cargaAdmissivelFinalTf": "tf",
    "criterioGovernante": "categoria",
}


class CasoPadraoCargaTest(ApiComBancoIsolado):
    @classmethod
    def setUpClass(cls):
        cls.entrada = json.loads((REFERENCIA / "entrada.json").read_text(encoding="utf-8"))
        with (REFERENCIA / "esperados.csv").open(encoding="utf-8", newline="") as arquivo:
            cls.gabarito = list(csv.DictReader(arquivo))

    def conferir_curva(self, curva):
        pares = [(int(linha["cotaPontaM"]), linha["metodo"]) for linha in self.gabarito]
        self.assertEqual([(p["cotaPontaM"], m) for p in curva for m in METODOS], pares)
        por_cota = {p["cotaPontaM"]: p for p in curva}
        for linha in self.gabarito:
            cota, metodo = int(linha["cotaPontaM"]), linha["metodo"]
            ponto = por_cota[cota]
            for campo, unidade in UNIDADES.items():
                referencia = linha[campo]
                with self.subTest(metodo=metodo, cota_m=cota, grandeza=campo, unidade=unidade):
                    obtido = ponto[campo] if campo == "nsptPonta" else ponto[metodo][campo]
                    msg = (
                        f"{metodo}, cota {cota} m, {campo} [{unidade}]: "
                        f"esperado {referencia or 'null'}, obtido {obtido}"
                    )
                    if referencia == "":
                        self.assertIsNone(obtido, msg)
                    elif unidade in TOLERANCIA:
                        self.assertIsNotNone(obtido, msg)
                        self.assertAlmostEqual(obtido, float(referencia), delta=TOLERANCIA[unidade], msg=msg)
                    elif campo == "nsptPonta":
                        self.assertEqual(obtido, int(referencia), msg)
                    else:
                        self.assertEqual(obtido, referencia, msg)

    def test_motor_contra_planilha(self):
        cadastro = self.entrada["estaca"]
        estaca = EstacaCalculo(
            tipo=cadastro["tipo"], diametro_m=cadastro["diametroCm"] / 100,
            cota_arrasamento_m=Decimal(str(cadastro["cotaArrasamento"])),
            capacidade_estrutural_tf=cadastro["capacidadeEstruturalTf"],
        )
        furo = self.entrada["sondagem"]
        boca = Decimal(str(furo["dadosCabecalho"]["cotaBoca"]))
        leituras = [
            LeituraSPT(i, boca - Decimal(str(l["profundidade"])), l["nspt"], SOLOS[chave_solo(l["solo"])])
            for i, l in enumerate(furo["leituras"], start=1)
        ]
        curva, _ = calcular_carga_admissivel(
            estaca, leituras, OpcoesCargaAdmissivel.model_validate(self.entrada["opcoes"]),
        )
        self.conferir_curva([p.model_dump(by_alias=True) for p in curva])

    def test_api_contra_planilha_e_memoria(self):
        self.entrar(1)

        def cadastrar(rota, dados):
            resposta = self.client.post(rota, json=dados)
            self.assertEqual(resposta.status_code, 201, resposta.text)
            return resposta.json()["id"]

        obra = cadastrar("/api/obras", {"nome": "Referência interna v1"})
        base = f"/api/obras/{obra}"
        estaca = cadastrar(f"{base}/estacas", self.entrada["estaca"])
        sondagem = cadastrar(f"{base}/sondagens", self.entrada["sondagem"])
        resposta = self.client.post(
            f"{base}/estacas/{estaca}/carga-admissivel",
            json={"sondagemId": sondagem, "cotaPontaM": 8, "opcoes": self.entrada["opcoes"]},
        )
        self.assertEqual(resposta.status_code, 200, resposta.text)
        dados = resposta.json()
        self.assertEqual(dados["cargaPrevistaTf"], self.entrada["estaca"]["cargaPrevistaTf"])
        self.conferir_curva(dados["curva"])
        memorial = dados["memorial"]
        self.assertEqual(memorial["cotaPontaM"], 8)
        self.assertEqual([l["nsptUsado"] for l in memorial["leiturasPonta"]], [6, 12, 18])
        for metodo, nspt, tensoes in (
            ("decourtQuaresma", [3, 6], [20, 30]),
            ("aokiVelloso", [2, 6], [8, 24]),
        ):
            camadas = [c[metodo] for c in memorial["camadasAtrito"]]
            with self.subTest(metodo=metodo, cota_m=8):
                self.assertEqual([c["nsptUsado"] for c in camadas], nspt)
                for camada, kpa in zip(camadas, tensoes, strict=True):
                    self.assertAlmostEqual(camada["tensaoKpa"], kpa, delta=1e-6, msg="Tensão de fuste (kPa)")
