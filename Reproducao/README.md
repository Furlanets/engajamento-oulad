# Engajamento inicial e notas na Open University

Análise exploratória do trabalho de Métodos de Computação Experimental e Quantitativa da PUC-Campinas. A comparação principal do artigo usa as notas da primeira avaliação com prazo conhecido da oferta CCC 2014J. Os grupos são definidos pela mediana de cliques registrados antes do prazo entre as matrículas elegíveis da própria oferta.

## Dados

A Open University produziu a [OULAD](https://doi.org/10.24432/C5KK69). Usamos a cópia da UCI acessada em 2 de novembro de 2026, sob licença CC BY 4.0. Baixe o [ZIP da UCI](https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip) e extraia os CSVs diretamente em uma pasta chamada `open+university+learning+analytics+dataset`, ao lado de `Reproducao`. A estrutura deve ficar assim:

```text
├── open+university+learning+analytics+dataset/
│   ├── assessments.csv
│   ├── studentAssessment.csv
│   ├── studentInfo.csv
│   ├── studentRegistration.csv
│   └── studentVle.csv
└── Reproducao/
    ├── analise.py
    ├── README.md
    └── requirements.txt
```

Os demais arquivos do ZIP podem permanecer na pasta da base.

## Execução

Com Python 3.12, entre na pasta `Reproducao`. No Windows, execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe analise.py
```

No macOS ou Linux, use `python3.12 -m venv .venv` e substitua `.\.venv\Scripts\python.exe` por `.venv/bin/python`.

## Conferência

O script lê os dados brutos e grava as saídas em `resultados/`. O diário registra 32.593 matrículas iniciais e 24.538 matrículas após as exclusões. Em `testes_exploratorios_por_oferta.csv`, a linha CCC 2014J deve apresentar 907 matrículas no grupo baixo, 910 no alto, diferença média de 11,70 pontos, IC bilateral de 95% de 9,66 a 13,74 e p unilateral de aproximadamente 1,28 × 10⁻²⁸. O arquivo `testes_complementares_recorte.csv` traz Mann–Whitney, A de Vargha–Delaney e o IC de 95% do d de Cohen. A semente das 10.000 reamostragens é 42.

- Figura 1 do artigo em `resultados/notas_por_grupo.png`, com a distribuição das notas dos grupos da oferta CCC 2014J.
- Figura 2 em `resultados/diferencas_por_oferta.png`, com a diferença média B − A e o IC bilateral de 95% para cada uma das 22 ofertas. O gráfico destaca a oferta com a maior amostra elegível.

Ao disponibilizar o material em um repositório, mantenha o script, este README e o arquivo de dependências na subpasta `Reproducao`. Os CSVs brutos podem ser obtidos pelo link da UCI.
