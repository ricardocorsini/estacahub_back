# Caso-padrão de capacidade de carga, versão 1

O caso verifica a compressão axial de uma estaca pré-moldada cravada, com seção circular de 40 cm, nas cotas de ponta 9, 8 e 7 m. A maior cota amostrada em que os dois métodos atingem a demanda de 18 tf é **8 m**. Os dados são sintéticos e pertencem exclusivamente aos testes.

| Cota da ponta (m) | Décourt–Quaresma (tf) | Aoki–Velloso (tf) | Atende 18 tf em ambos |
|---:|---:|---:|---|
| 9 | 4,277949 | 5,638218 | Não |
| 8 | 20,305470 | 40,000000 | Sim |
| 7 | 29,078222 | 40,000000 | Sim |

## Entradas e referência

O arquivo [entrada.json](./entrada.json) usa os campos dos cadastros e as opções enviadas ao cálculo. A boca está na cota 11 m, o arrasamento na cota 10 m e o término do furo a 4 m de profundidade. A capacidade estrutural cadastrada vale 40 tf. O caso usa ponta calculada e inclui o último metro de fuste. Os fatores de redução e limitação da ponta estão desativados.

| Profundidade (m) | Cota (m) | Solo | NSPT medido |
|---:|---:|---|---:|
| 1 | 10 | Argila | 2 |
| 2 | 9 | Argila | 6 |
| 3 | 8 | Areia | 12 |
| 4 | 7 | Areia | 18 |

| Solo | C de DQ (kPa) | α de DQ | β de DQ | K de AV (kPa) | α de AV |
|---|---:|---:|---:|---:|---:|
| Argila | 120 | 1 | 1 | 200 | 6% |
| Areia | 400 | 1 | 1 | 1.000 | 1,4% |

A referência é a variante por furo documentada pelo EstacaHub na revisão `679ba82`, com os coeficientes da revisão `5f5cded` do GEOSPT-STRUCT. A planilha implementa este perfil fixo, com uma leitura a cada metro a partir do arrasamento. [Contrato do EstacaHub](https://github.com/ricardocorsini/estacahub_back/blob/679ba825eb514768832cd5724df9f25d2a4bd4f4/docs/carga-admissivel.md) · [Referência dos coeficientes](https://github.com/itanervale/GEOSPT-STRUCT/blob/5f5cded75e94dbce2bea90eb685deef74d1dfd1f/src/engine/geospt-engine.js)

## Conta manual na cota 8 m

O comprimento de fuste é 2 m. A área de ponta é π × 0,4²/4 = 0,04π m² e o perímetro é 0,4π m. Os três NSPT da janela de ponta, nas cotas 9, 8 e 7, valem 6, 12 e 18. Após a limitação individual a [1, 50], a parte inteira da média vale 12. A ponta está em areia. Cada metro do fuste usa a leitura da sua cota superior, portanto os dois trechos usam argila. O limite estrutural é 40 × 9,80665 = 392,266 kN.

| Fuste | NSPT medido | N adotado DQ | Tensão DQ (kPa) | N adotado AV | Tensão AV (kPa) |
|---|---:|---:|---:|---:|---:|
| 10 até 9 m | 2 | 3 | 20 | 2 | 8 |
| 9 até 8 m | 6 | 6 | 30 | 6 | 24 |

**Décourt–Quaresma.** O atrito unitário é β × 10 × (N/3 + 1), com N de fuste limitado a [3, 50]. A resistência lateral é (20 + 30) × 0,4π × 1 = 20π = **62,831853 kN**. A tensão de ponta é α × C × N = 1 × 400 × 12 = 4.800 kPa. A resistência de ponta é 4.800 × 0,04π = 192π = **603,185789 kN**.

A ruptura soma 666,017643 kN. O critério global fornece 666,017643/2 = 333,008821 kN. O critério por parcelas fornece 20π/1,30 + 192π/4 = **199,128642 kN** e governa a carga geotécnica. Aplicando o limite estrutural, a carga final permanece em **199,128642 kN = 20,305470 tf**.

**Aoki–Velloso.** Para esta estaca, F1 = 1 + 0,4/0,8 = 1,5 e F2 = 2 × F1 = 3. O atrito unitário é α × K × N/F2, com N de fuste limitado a [1, 50]. Em argila, 0,06 × 200 × N/3 dá 8 e 24 kPa. A resistência lateral é (8 + 24) × 0,4π × 1 = 12,8π = **40,212386 kN**. A tensão de ponta é 1.000 × 12/1,5 = 8.000 kPa. A resistência de ponta é 8.000 × 0,04π = 320π = **1.005,309649 kN**.

A ruptura soma 1.045,522035 kN. O fator global 2 fornece **522,761018 kN = 53,306789 tf** de carga geotécnica. O limite estrutural governa a carga final de **392,266000 kN = 40,000000 tf**.

## Reprodução e revisão do gabarito

1. Abra [referencia.xlsx](./referencia.xlsx). A aba **Perfil** reúne os dados, os coeficientes e o atrito por trecho. A aba **Curvas** mostra o NSPT médio adotado na ponta e as parcelas para cada combinação de método e cota. Na ponta de cota 7 m a média usa somente as duas leituras disponíveis (12 e 18).
2. Na versão 1, os pares de resistências (fuste, ponta), em kN, foram conferidos em múltiplos de π. Na ordem DQ e AV, são (8π, 28,8π) e (3,2π, 32π) na cota 9, (20π, 192π) e (12,8π, 320π) na cota 8, e (40π, 240π) e (35,2π, 400π) na cota 7. A conta manual e as células da planilha coincidiram antes da transcrição para [esperados.csv](./esperados.csv). O CSV congela nove casas decimais, com campo vazio para o critério parcial inaplicável ao AV.
3. Na raiz do backend, instale `python -m pip install -r requirements-dev.txt` e rode `python -m unittest tests.test_caso_padrao_carga -v`. A suíte completa usa `python -m unittest discover -s tests -v`. O teste da API cria os cadastros pelas rotas autenticadas em SQLite em memória. O teste do motor usa as mesmas entradas. Ambos comparam os valores brutos ao CSV, com tolerância absoluta de 0,000001 kN ou 0,0000001 tf. Cota, NSPT, critério governante e ausência de valor parcial são exatos. A tensão de fuste no memorial admite diferença de 0,000001 kPa.
4. Para revisar uma divergência, identifique método, cota, unidade e primeira parcela divergente. Confronte entrada e fórmulas com a revisão de referência. Registre no commit a hipótese alterada, a justificativa e as diferenças antes/depois. Recalcule a planilha e a conta manual antes de atualizar o CSV. O comando de testes apenas lê o gabarito.

Para conferir a sensibilidade do teste, em uma cópia temporária do CSV altere 199,128642043 kN de carga final DQ na cota 8 em +1 kN (o arquivo usa ponto decimal). Os dois testes devem identificar essa divergência. Restaure a cópia de referência antes da execução normal.
