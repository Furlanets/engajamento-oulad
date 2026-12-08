"""Reproduz a construção dos grupos e análise exploratória da OULAD."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

PROJECT = Path(__file__).resolve().parent
RAW = PROJECT.parent / 'open+university+learning+analytics+dataset'
OUT = PROJECT / 'resultados'
OUT.mkdir(exist_ok=True)
keys = ['code_module', 'code_presentation', 'id_student']
def read(name):
    return pd.read_csv(RAW / name, na_values=['?'])

def bootstrap_cohen_ci(low, high, repetitions, seed):
    rng = np.random.default_rng(seed)
    batch_size = 200
    effects = np.empty(repetitions)
    for start in range(0, repetitions, batch_size):
        stop = min(start + batch_size, repetitions)
        low_samples = rng.choice(low, size=(stop - start, len(low)))
        high_samples = rng.choice(high, size=(stop - start, len(high)))

        low_ss = (len(low) - 1) * low_samples.var(axis=1, ddof=1)
        high_ss = (len(high) - 1) * high_samples.var(axis=1, ddof=1)
        pooled_sd = np.sqrt((low_ss + high_ss) / (len(low) + len(high) - 2))
        differences = high_samples.mean(axis=1) - low_samples.mean(axis=1)

        batch_effects = effects[start:stop]
        batch_effects.fill(np.nan)
        np.divide(differences, pooled_sd, out=batch_effects, where=pooled_sd > 0)

    valid_effects = effects[np.isfinite(effects)]
    if valid_effects.size == 0:
        return np.nan, np.nan, 0
    lower, upper = np.quantile(valid_effects, [0.025, 0.975])
    return lower, upper, valid_effects.size


def plot_offer_intervals(tests, selected_offer, path):
    """Gera a Figura 2 com a diferença B − A e o IC de cada oferta."""
    fig, ax = plt.subplots(figsize=(4.05, 5.0), dpi=260)
    ax.axvline(0, color='#515151', lw=0.85, linestyle='--', zorder=1)
    labels = []
    for i, row in enumerate(tests.itertuples(index=False)):
        label = f'{row.module} {row.presentation}'
        labels.append(label)
        highlight = label == selected_offer
        color = '#0e5877' if highlight else '#536474'
        if highlight:
            ax.axhspan(i - .44, i + .44, color='#e5f2f7', zorder=0)
        errors = [[row.diferenca - row.ic95_inferior], [row.ic95_superior - row.diferenca]]
        ax.errorbar(
            row.diferenca, i, xerr=errors, fmt='s' if highlight else 'o',
            color=color, markersize=4.6 if highlight else 3.2, capsize=2, lw=1.05, zorder=3,
        )
    ax.set_yticks(range(len(labels)), labels=labels, fontsize=8.2)
    for label in ax.get_yticklabels():
        if label.get_text() == selected_offer:
            label.set_color('#0e5877')
            label.set_fontweight('bold')
    ax.invert_yaxis()
    ax.tick_params(axis='y', length=0, pad=4)
    ax.tick_params(axis='x', labelsize=8.5, length=3)
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f'{value:.0f}'.replace('-', '−')))
    ax.grid(axis='x', color='#e6eaec', lw=.65)
    ax.set_axisbelow(True)
    ax.set_xlabel('Diferença média B − A (pontos)', fontsize=9.5)
    for side in ('top', 'right', 'left'):
        ax.spines[side].set_visible(False)
    ax.spines['bottom'].set_color('#8d989e')
    fig.tight_layout(pad=.45)
    fig.savefig(path)
    plt.close(fig)


a = read('assessments.csv')
info = read('studentInfo.csv')
reg = read('studentRegistration.csv')
scores = read('studentAssessment.csv')
assert not info.duplicated(keys).any()
assert not reg.duplicated(keys).any()
assert not a.duplicated('id_assessment').any()
assert not scores.duplicated(['id_assessment', 'id_student']).any()

# A primeira avaliação é escolhida no calendário da oferta, sem consultar notas.
first = (a.dropna(subset=['date']).sort_values(['code_module','code_presentation','date','id_assessment'])
         .drop_duplicates(['code_module','code_presentation']))
base = info.merge(reg, on=keys, validate='one_to_one').merge(first, on=keys[:2], validate='many_to_one')
counts = {'matriculas_iniciais': len(base)}
base = base[(base.date_unregistration.isna()) | (base.date_unregistration >= base.date)].copy()
counts['apos_desistencia_antecipada'] = len(base)
base = base.merge(scores, on=['id_assessment','id_student'], how='left', validate='many_to_one')
counts['sem_nota'] = int(base.score.isna().sum())
base = base[base.score.notna()].copy()
counts['apos_nota'] = len(base)

# Preserva todas as linhas dos logs. Repetições podem ser eventos agregados
# distintos; excluir duplicatas idênticas mudaria a medida sem comprovação.
clicks = []
lookup = base[keys + ['date']].rename(columns={'date':'deadline'})
for chunk in pd.read_csv(RAW / 'studentVle.csv', na_values=['?'], chunksize=500000):
    chunk = chunk.merge(lookup, on=keys, how='inner', validate='many_to_one')
    chunk = chunk[chunk.date < chunk.deadline]
    clicks.append(chunk.groupby(keys, as_index=False).sum(numeric_only=True)[keys + ['sum_click']])
clicks = pd.concat(clicks).groupby(keys, as_index=False).sum()
base = base.merge(clicks, on=keys, how='left', validate='one_to_one')
# Sem linha significa nenhum clique registrado, não prova de ausência de estudo.
base['sem_registro_vle'] = base.sum_click.isna()
base['sum_click'] = base.sum_click.fillna(0)
counts['sem_registro_vle'] = int(base.sem_registro_vle.sum())
counts['notas_transferidas'] = int((base.is_banked == 1).sum())
base.to_csv(OUT / 'elegiveis_com_transferidas.csv', index=False)
base = base[base.is_banked == 0].copy()
counts['apos_excluir_transferidas'] = len(base)
base['mediana'] = base.groupby(keys[:2]).sum_click.transform('median')
base['grupo'] = np.where(base.sum_click < base.mediana, 'baixo', 'alto')
base.to_csv(OUT / 'dados_limpos.csv', index=False)
counts['estudantes_distintos'] = int(base.id_student.nunique())
counts['estudantes_em_mais_de_uma_oferta'] = int((base.groupby('id_student').size() > 1).sum())
summ = base.groupby(keys[:2] + ['grupo']).agg(n=('score','size'), estudantes=('id_student','nunique'), media=('score','mean'), desvio=('score','std'), cliques_mediana=('sum_click','median')).reset_index()
summ.to_csv(OUT / 'descritiva_por_oferta.csv', index=False)
tests=[]
for (module, presentation), g in base.groupby(keys[:2]):
    lo=g.loc[g.grupo=='baixo','score']; hi=g.loc[g.grupo=='alto','score']
    if len(lo)<2 or len(hi)<2: continue
    t=stats.ttest_ind(hi, lo, equal_var=False, alternative='greater')
    diff=hi.mean()-lo.mean(); se=np.sqrt(hi.var(ddof=1)/len(hi)+lo.var(ddof=1)/len(lo))
    df=(hi.var(ddof=1)/len(hi)+lo.var(ddof=1)/len(lo))**2/((hi.var(ddof=1)/len(hi))**2/(len(hi)-1)+(lo.var(ddof=1)/len(lo))**2/(len(lo)-1))
    critical=stats.t.ppf(.975,df)
    pooled=np.sqrt(((len(hi)-1)*hi.var(ddof=1)+(len(lo)-1)*lo.var(ddof=1))/(len(hi)+len(lo)-2))
    tests.append(dict(module=module,presentation=presentation,n_baixo=len(lo),n_alto=len(hi),media_baixo=lo.mean(),media_alto=hi.mean(),diferenca=diff,t=t.statistic,p_unilateral=t.pvalue,ic95_inferior=diff-critical*se,ic95_superior=diff+critical*se,d_cohen=diff/pooled if pooled else np.nan))
tests=pd.DataFrame(tests)
tests.to_csv(OUT/'testes_exploratorios_por_oferta.csv',index=False)
counts['ofertas_sem_dois_grupos_testaveis'] = int(base.groupby(keys[:2]).ngroups-len(tests))
with (OUT/'diario.json').open('w',encoding='utf-8') as f: json.dump(counts,f,ensure_ascii=False,indent=2)
# Recorte ilustrativo escolhido pelo maior n elegível; não é confirmação pré-registrada.
if len(tests):
    chosen=tests.assign(n=tests.n_baixo+tests.n_alto).sort_values(['n','module','presentation'],ascending=[False,True,True]).iloc[0]
    plot_offer_intervals(tests, f'{chosen.module} {chosen.presentation}', OUT / 'diferencas_por_oferta.png')
    g=base[(base.code_module==chosen.module)&(base.code_presentation==chosen.presentation)]
    low = g.loc[g.grupo == 'baixo', 'score'].to_numpy()
    high = g.loc[g.grupo == 'alto', 'score'].to_numpy()
    mann_whitney = stats.mannwhitneyu(high, low, alternative='greater', method='asymptotic')
    repetitions = 10_000
    seed = 42
    lower, upper, valid = bootstrap_cohen_ci(low, high, repetitions, seed)
    complementary = pd.DataFrame([{
        'module': chosen.module,
        'presentation': chosen.presentation,
        'n_baixo': len(low),
        'n_alto': len(high),
        'u_mann_whitney': mann_whitney.statistic,
        'p_mann_whitney_unilateral': mann_whitney.pvalue,
        'a_vargha_delaney': mann_whitney.statistic / (len(high) * len(low)),
        'd_cohen': chosen.d_cohen,
        'ic95_d_cohen_inferior': lower,
        'ic95_d_cohen_superior': upper,
        'bootstrap_reamostragens': repetitions,
        'bootstrap_reamostragens_validas': valid,
        'bootstrap_semente': seed,
    }])
    complementary.to_csv(OUT / 'testes_complementares_recorte.csv', index=False)

    fig,ax=plt.subplots(figsize=(6,4)); ax.boxplot([low, high],tick_labels=['Baixo','Alto'],showfliers=False)
    ax.set(title=f'Nota na primeira avaliação — {chosen.module} {chosen.presentation}',xlabel='Engajamento inicial',ylabel='Nota (0–100)',ylim=(0,105)); fig.tight_layout(); fig.savefig(OUT/'notas_por_grupo.png',dpi=180); plt.close(fig)
    print('RECORTE EXPLORATÓRIO',chosen.to_json(force_ascii=False))
print(json.dumps(counts,ensure_ascii=False,indent=2))
