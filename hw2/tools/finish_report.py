#!/usr/bin/env python3
"""Generate the final HW2 report from local evidence."""
from pathlib import Path
import collections,csv,hashlib,json,math,re,statistics as st,subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path.cwd();H=R/'hw2';D=H/'results';P=H/'plots';E=R/'evidence/hw2-2026-12-08'
def read(n):
 with (D/(n+'.csv')).open() as f:return list(csv.DictReader(f))
def table(head,rows):return '\n'.join(['| '+' | '.join(map(str,head))+' |','|'+'|'.join(['---']*len(head))+'|']+['| '+' | '.join(map(str,x))+' |' for x in rows])
def med(v):return st.median(v)
def spread(v):return 100*(max(v)-min(v))/med(v)
G={};summary=[]
for ds in ['methods','methods_long','sigma','review','hunt2_perf']:
 g=collections.defaultdict(list)
 for x in read(ds):
  z=float(x['time']);assert math.isfinite(z) and z>0
  g[int(x['threads']),x.get('method',x.get('impl','')),x.get('sigma',''),x.get('v','')].append(z)
 for k,v in g.items():
  assert len(v) in [5,10],(ds,k,len(v))
  summary.append([ds,*k,len(v),med(v),min(v),max(v),spread(v)])
 G[ds]=g
def vals(ds,p,m,s='',v=''):return G[ds][p,m,s,str(v)]
def t(ds,p,m,s='',v=''):return med(vals(ds,p,m,s,v))
def own(ds,p,m):return t(ds,1,m)/t(ds,p,m)
def seq(ds,p,m,v=''):return t(ds,1,'seq',v=v)/t(ds,p,m,v=v)
def interval(v):return f'{min(v):.6f}–{max(v):.6f}'
head=['dataset','threads','method','sigma','variant','repeats','median_s','min_s','max_s','spread_pct']
for name,rows in [('summary',summary),('spread_over_10',[x for x in summary if x[-1]>10])]:
 with (D/(name+'.csv')).open('w',newline='') as f:w=csv.writer(f);w.writerow(head);w.writerows(rows)
ps=[1,2,4,6,8,14,20,40];methods=['seq','critical','atomic','private','reduction'];sigs=['0','0.1','0.01','0.001']
mtable=table(['Потоков']+methods,[(p,*[f'{t("methods",p,m):.6f}' for m in methods]) for p in ps])
stable=table(['Потоков']+[m+': S_own / S_seq' for m in methods[1:]],[(p,*[f'{own("methods",p,m):.2f} / {seq("methods",p,m):.2f}' for m in methods[1:]]) for p in ps])
ltable=table(['Метод','T(1), с','T(14), с','Min–max T14','S_own','S_seq'],[(m,f'{t("methods_long",1,m):.6f}',f'{t("methods_long",14,m):.6f}',interval(vals('methods_long',14,m)),f'{own("methods_long",14,m):.2f}',f'{seq("methods_long",14,m):.2f}') for m in ['seq','atomic','private','reduction']])
sigtable=table(['Распределение','atomic, с','private, с','reduction, с'],[(('Равномерное' if s=='0' else 'σ='+s),*[f'{t("sigma",14,m,s):.6f}' for m in ['atomic','private','reduction']]) for s in sigs])
mg=collections.defaultdict(list)
for x in read('merge'):mg[int(x['threads']),int(x['n'])].append(x)
def phase(p,n,c):return med(float(x[c]) for x in mg[p,n])
pt=table(['Потоков','INIT, с','DEPOSIT, с','MERGE, с','RELEASE, с','TIME, с','MERGE/TIME'],[(p,*[f'{phase(p,5000000,c):.6f}' for c in ['init','deposit','merge','release','time']],f'{100*phase(p,5000000,"merge")/phase(p,5000000,"time"):.1f}%') for p in [1,2,4,8]])
phase_spreads=[]
with (D/'merge_phase_summary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['threads','n','phase','repeats','median_s','min_s','max_s','spread_pct'])
 for (p,n),v in sorted(mg.items()):
  ss=[]
  for c in ['init','deposit','merge','release','time']:
   times=[float(x[c]) for x in v];ss.append(spread(times))
   w.writerow([p,n,c,len(times),med(times),min(times),max(times),spread(times)])
  phase_spreads.append(max(ss))
pt_range=table(['Потоков','DEPOSIT: min–max, с','MERGE: min–max, с'],[(p,interval([float(x['deposit']) for x in mg[p,5000000]]),interval([float(x['merge']) for x in mg[p,5000000]])) for p in [1,2,4,8]])
cross=[]
for p in [1,2,4,8]:
 ns=sorted(n for pp,n in mg if pp==p);low=[n for n in ns if phase(p,n,'merge')>=phase(p,n,'deposit')];high=[n for n in ns if phase(p,n,'merge')<phase(p,n,'deposit')]
 hi=min(high) if high else None;lo=max(n for n in low if hi is None or n<hi) if low else None
 cross.append((p,lo,hi))
ct=table(['Потоков','Последний N: MERGE≥DEPOSIT','Первый N: MERGE<DEPOSIT','Интервал N/ng'],[(p,lo or '—',hi or 'не найден',f'{lo/1048576:.3f}–{hi/1048576:.3f}' if lo and hi else '—') for p,lo,hi in cross])
rt=table(['V','Метод','T(1), с','T(14), с','Min–max T14','S_seq14'],[(v,m,f'{t("review",1,m,v=v):.6f}',f'{t("review",14,m,v=v):.6f}',interval(vals('review',14,m,v=v)),f'{seq("review",14,m,v=v):.2f}') for v in [9,10] for m in ['seq','atomic','private','reduction','custom']])
h2table=table(['Потоков','hunt2, с','fix2, с','T_hunt2/T_fix2','S_own fix2'],[(p,f'{t("hunt2_perf",p,"hunt2"):.6f}',f'{t("hunt2_perf",p,"fix2"):.6f}',f'{t("hunt2_perf",p,"hunt2")/t("hunt2_perf",p,"fix2"):.2f}',f'{own("hunt2_perf",p,"fix2"):.2f}') for p in [1,2,4,8]])
hunt=read('hunt_tsan');numerics=read('hunt_numerical');hg=collections.defaultdict(list);ng=collections.defaultdict(list);ht=collections.defaultdict(list)
for x in hunt:
 hg[int(x['fragment'])].append(x);ht[int(x['fragment']),x['version'],x['requested_threads'],x['n']].append(x)
for x in numerics:ng[int(x['fragment'])].append(x)
assert len(hunt)==170 and all(x['fatal']=='0' for x in hunt)
hunt_table=table(['Фрагмент','Запусков','С сообщениями о гонках','Сообщений, min–max','Численных выходов за допуск'],[(h,len(hg[h]),sum(int(x['race_reports'])>0 for x in hg[h]),f'{min(int(x["race_reports"]) for x in hg[h])}–{max(int(x["race_reports"]) for x in hg[h])}',sum(x['outside_tolerance']=='1' for x in ng[h])) for h in range(1,9)])
with (D/'hunt_tsan_summary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['fragment','version','requested_threads','n','runs','reports_sequence','detected_runs'])
 for k,v in sorted(ht.items()):w.writerow([*k,len(v),';'.join(x['race_reports'] for x in v),sum(int(x['race_reports'])>0 for x in v)])
def sample(h):
 return next((x for x in ng[h] if x['outside_tolerance']=='1'),ng[h][0])
def log(h):
 candidates=[x for x in ng[h] if x['outside_tolerance']=='1'] if h==3 else [x for x in ng[h] if int(x['race_reports'])>0]
 return f'[лог]({(candidates or ng[h])[0]["log"]})'
verdicts=table(['Фрагмент','Вердикт и доказательство','Исправление'],[
 ['hunt1','Общие x/fx: TSan; '+log(1),'[fix1.c](src/fix1.c)'],
 ['hunt2',f'Гонки glibc rand не обнаружены; p=4: {t("hunt2_perf",4,"hunt2"):.6f} с против fix2 {t("hunt2_perf",4,"fix2"):.6f} с','[fix2.c](src/fix2.c)'],
 ['hunt3',f'Неверный lastprivate: N={sample(3)["n"]}, ответ {sample(3)["result"]}, ожидалось {sample(3)["expected"]}; '+log(3),'[fix3.c](src/fix3.c)'],
 ['hunt4','Гонки mean/u после single nowait; '+log(4),'[fix4.c](src/fix4.c)'],
 ['hunt5',f'Гонки f[i±1]: ошибка производной {float(sample(5)["result"]):.3e}; '+log(5),'[fix5.c](src/fix5.c)'],
 ['hunt6',f'Зависимый проход in-place: отличие checksum {float(sample(6)["abs_error"]):.6g}; '+log(6),'[fix6.c](src/fix6.c)'],
 ['hunt7','Гонки ready/data при верной сумме; '+log(7),'[fix7.c](src/fix7.c)'],
 ['hunt8','Корректный static/nowait; 0 сообщений в 20 запусках','Не требуется']])
precision=read('review_precision')
precision_table=table(['V','Потоков','float: исходные координаты','float: округлённые координаты','double-адаптер','Допуск'],[(x['variant'],x['threads'],*[f'{float(x[c]):.3e}' for c in ['float_vs_double_ref','float_vs_quantized_ref','double_adapter_error','tolerance']]) for x in precision])
repeats=json.loads((E/'adaptive-repeats.json').read_text());remaining=[x for x in summary if x[-1]>10]
spreadtable=table(['Серия','Конфигураций с разбросом >10%','Всего'],[(ds,sum(x[0]==ds for x in remaining),sum(x[0]==ds for x in summary)) for ds in G])
spreadtable+=f'\n| private: время/фазы | {sum(x>10 for x in phase_spreads)} | {len(mg)} |'
# Additional graphs use the same CSV data as the tables.
fig,ax=plt.subplots(figsize=(9,5),layout='constrained')
for m in ['atomic','private','reduction']:
 v=[vals('sigma',14,m,s) for s in sigs];y=[med(x) for x in v]
 ax.errorbar(range(4),y,yerr=[[a-min(x) for a,x in zip(y,v)],[max(x)-a for a,x in zip(y,v)]],fmt='o-',capsize=3,label=m)
ax.set(xticks=range(4),xticklabels=['U','0.1','0.01','0.001'],xlabel='Распределение / σ',ylabel='Время, с',title='Вариант 7: сужение сгустка, 14 потоков');ax.legend();fig.savefig(P/'sigma_time.png',dpi=150);plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
for ax,ds,title in zip(axes,['methods','methods_long'],['N=5 млн','N=200 млн']):
 ms=['atomic','private','reduction'];ax.bar(ms,[seq(ds,14,m) for m in ms]);ax.axhline(1,color='grey',ls='--');ax.set(title=title,ylabel='Ускорение относительно seq(1)')
fig.suptitle('Размер задачи меняет пользу параллелизма: 14 потоков');fig.savefig(P/'problem_size.png',dpi=150);plt.close(fig)
fig,ax=plt.subplots(figsize=(9,5),layout='constrained');bottom=[0.0]*4
for c,label in [('init','Выделение и обнуление'),('deposit','Раскладка'),('merge','Слияние'),('release','Освобождение и завершение')]:
 y=[phase(p,5000000,c) for p in [1,2,4,8]];ax.bar(range(4),y,bottom=bottom,label=label);bottom=[a+b for a,b in zip(bottom,y)]
ax.set(xticks=range(4),xticklabels=['1','2','4','8'],xlabel='Потоков',ylabel='Медианное время фазы, с',title='Private, N=5 млн');ax.legend();fig.savefig(P/'private_phases.png',dpi=150);plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(11,5),layout='constrained')
for ax,v,title in zip(axes,[9,10],['V=9, равномерное','V=10, сгусток']):
 ms=['seq','atomic','private','reduction','custom'];y=[vals('review',14,m,v=v) for m in ms];a=[med(x) for x in y]
 ax.bar(ms,a,yerr=[[m-min(x) for m,x in zip(a,y)],[max(x)-m for m,x in zip(a,y)]],capsize=3);ax.set(yscale='log',title=title,ylabel='Время, с, 14 потоков');ax.tick_params(axis='x',rotation=30)
fig.savefig(P/'review.png',dpi=150);plt.close(fig)
fig,ax=plt.subplots(figsize=(9,4.5),layout='constrained')
for m in ['hunt2','fix2']:
 v=[vals('hunt2_perf',p,m) for p in [1,2,4,8]];y=[med(x) for x in v]
 ax.errorbar([1,2,4,8],y,yerr=[[a-min(x) for a,x in zip(y,v)],[max(x)-a for a,x in zip(y,v)]],fmt='o-',capsize=3,label=m)
ax.set(yscale='log',xlabel='Потоков',ylabel='Время вычислительного цикла, с',title='Monte Carlo: общий rand и генератор по индексу');ax.legend();fig.savefig(P/'hunt2_perf.png',dpi=150);plt.close(fig)
base=(E/'report-before.md').read_text();prefix=base.split('## 7. Охота',1)[0].split('\n',1)[1].rstrip()
committed=subprocess.check_output(['git','show','f1c128f:hw2/REPORT.md'],text=True)
forecast=lambda x:x.split('## 1. Прогноз\n',1)[1].split('## 2. Стенд',1)[0]
assert forecast(prefix)==forecast(committed)
body=f'''

### Фактически выполненные проверки и параметры

Измерения я выполнил 8 декабря 2026 года после фиксации прогноза в коммите f1c128f. Предварительные разделы выше сохранены в исходной редакции; здесь и далее указаны фактические параметры. Использовал отдельную копию этого коммита внутри файловой системы Ubuntu, питание от сети и режим Windows «Оптимальная производительность» (BatteryStatus=2, overlay ded574b5-45a0-4f42-8737-46345c09c238). Частоты, температуру и размещение по P/E-ядрам отдельно не записывал.

Свежие GCC/Clang-сборки с -Werror и make test прошли. Для каждого компилятора проверены 15 сочетаний варианта/команды CIC (V=7,2,9,10,12; p=1,2,4), 63 сочетания fix/N/p, периодические границы и корректный hunt8. Make tsan с Clang + Archer дал 18 успешных запусков CIC и исправлений на 2/4 потоках без сообщений о гонках. Дополнительно проверены CIC V=7 при N=5000000 и V=10 при N=500000 на 14 потоках: все реализованные методы уложились в допуски 5.001e-6 и 5.01e-7 соответственно; максимальный напечатанный остаток во втором случае — 9.02e-10. Логи — в [evidence/hw2-2026-12-08](../evidence/hw2-2026-12-08/).

Калибровка seq при N=5000000 заняла 0.008625 с. Это намного меньше ориентира 0.5–5 с, поэтому кроме предусмотренной заданием общей серии я собрал отдельную серию N=200000000 для seq/atomic/private/reduction на 1 и 14 потоках. В ней seq(1) имеет медиану {t('methods_long',1,'seq'):.6f} с и диапазон {interval(vals('methods_long',1,'seq'))} с. Ориентир 0.5 с не достигнут по медиане и в этой серии: это ограничивает точность выводов о небольших различиях. Время генерации координат я не включал в TIME ради искусственного удлинения измерения. Серии разных N не смешиваются; critical на увеличенном N не измерялся.

Все конфигурации получили один прогрев и пять исходных повторов. При разбросе выше 10% я сохранил первую серию в *_initial.csv и добавил ещё пять повторов проблемной конфигурации: {len(repeats)} повторённых конфигураций, данные — results/repeats/, команды и причины — [adaptive-repeats.json](../evidence/hw2-2026-12-08/adaptive-repeats.json). Для private порог проверялся также по отдельным фазам. Итоговые CSV содержат 5 или 10 наблюдений на конфигурацию; дополнительные имеют номера rep=6…10. Медианы и min–max рассчитаны по всем наблюдениям, без удаления выбросов и выбора более удачной серии. Порядок конфигураций bench.py перемешивался, адаптивных повторов — перемешан с seed=7; несколько измеряемых конфигураций одновременно не запускались.

Сборка производительности — GCC 13.3.0, -O2 -std=c11 -Wall -Wextra -Werror -fopenmp -lm; OMP_DYNAMIC=FALSE, OMP_PROC_BIND=FALSE, OMP_STACKSIZE=512M, ulimit -s 1048576. Времена охоты под TSan не использую для оценки скорости: инструментирование существенно меняет исполнение. Основные команды из hw2/:

~~~bash
make CC=gcc WERROR=-Werror all test
make clean
make CC=clang WERROR=-Werror all test
make tsan
make hunt-tsan
make clean
make CC=gcc WERROR=-Werror all
export OMP_DYNAMIC=FALSE OMP_PROC_BIND=FALSE OMP_STACKSIZE=512M
ulimit -s 1048576
make bench-methods bench-sigma bench-merge bench-review bench-hunt2
python3 ../tools/bench.py --cmd './build/cic 7 {{method}} {{n}}' --threads 1,14 --set method=seq,atomic,private,reduction --set n=200000000 --repeat 5 --warmup 1 --shuffle --out results/methods_long.csv
python3 tools/repeat_spread.py
make plots
~~~

Дополнительная обработка выполнена через tools/finish_report.py, проверка ответов hunt — через tools/check_hunt_results.py. Фактические команды сохранены в JSON-метаданных. Повторный запуск repeat_spread.py поверх существующих initial-файлов запрещён, чтобы не смешать серии.

## 4. Результаты

### 4.1. Стратегии × потоки, N=5000000

Медианное время в секундах. Seq при разных запрошенных командах содержит тот же последовательный цикл; меняется лишь окружающее выполнение, включая параллельную генерацию вне таймера. Изменения его времени не являются ускорением самого seq.

{mtable}

![Время стратегий](plots/methods_time.png)

Ниже приведены оба ускорения. База S_seq — seq на одном потоке ({t('methods',1,'seq'):.6f} с), S_own — каждая стратегия на одном потоке в этой же серии. Эффективность E_own=S_own/p и полная сводка находятся в [methods_summary.csv](results/methods_summary.csv); min–max и разброс всех серий — в [summary.csv](results/summary.csv).

{stable}

![Масштабирование относительно собственной версии](plots/methods_speedup.png)

![Ускорение относительно seq](plots/methods_vs_seq.png)

На TMAX=14 минимальная медиана среди всех методов у {min(methods,key=lambda m:t('methods',14,m))}, среди параллельных — у {min(methods[1:],key=lambda m:t('methods',14,m))}. У atomic S_own(14)={own('methods',14,'atomic'):.2f}, но S_seq(14)={seq('methods',14,'atomic'):.2f}: улучшение относительно дорогой однопоточной atomic не означает выигрыша у seq. Для маленьких различий учитываю min–max и изменчивость однопоточной базы.

### 4.2. Дополнительная длинная серия, N=200000000

{ltable}

![Влияние числа частиц](plots/problem_size.png)

На большом N минимальная медиана на 14 потоках у {min(['seq','atomic','private','reduction'],key=lambda m:t('methods_long',14,m))}, но интервалы private и reduction перекрываются: устойчивого преимущества одного из них я не установил. Оба выигрывают у seq. Это результат для другого объёма работы, который нельзя подставлять в сравнение с прогнозом для 5 млн. Координаты 1D занимают 1600000000 байт (около 1.49 ГиБ), дополнительно выделяются сетки; генератор и ng не изменялись.

### 4.3. Распределение частиц, p=14, N=5000000

{sigtable}

![Влияние сужения сгустка](plots/sigma_time.png)

От равномерного распределения к σ=0.001 atomic замедлился в {t('sigma',14,'atomic','0.001')/t('sigma',14,'atomic','0'):.2f} раза. Между σ=0.1 и 0.001 отношение равно {t('sigma',14,'atomic','0.001')/t('sigma',14,'atomic','0.1'):.2f} для atomic и {t('sigma',14,'private','0.001')/t('sigma',14,'private','0.1'):.2f} для private. Ширина меняет локальность и число конфликтующих обновлений, а не количество частиц.

### 4.4. Цена раскладки и слияния private

Отдельная серия N=5000000; INIT включает выделение/обнуление копий, RELEASE — освобождение и завершение команды. Раздельные медианы фаз не обязаны в точности складываться в медиану TIME.

{pt}

{pt_range}

Интервалы и разброс всех фаз при каждом N находятся в [merge_phase_summary.csv](results/merge_phase_summary.csv).

![Фазы private](plots/private_phases.png)

![Слияние относительно раскладки](plots/merge_cost.png)

{ct}

«Слияние доминирует» здесь означает MERGE≥DEPOSIT, а не MERGE>50% общего TIME: существенное время занимает INIT. При p=8 переход находится в исследованном интервале {next((f'{lo/1048576:.3f}–{hi/1048576:.3f}' for p,lo,hi in cross if p==8 and lo and hi),'не найден')} частиц на узел вместо прогнозных ≈8. Это границы по измеренным N, не точное положение непрерывного порога. Данные — [merge.csv](results/merge.csv), [merge_summary.csv](results/merge_summary.csv).

### 4.5. Внешняя 2D-версия, N=500000

{rt}

![Внешний код и мои методы](plots/review.png)

Варианты 9/10 имеют одинаковую сетку 64², различается распределение. Custom — адаптированный внешний вызов вместе с упаковкой, выделением памяти и сворачиванием защитных узлов. Его TIME не равен времени только исходной cgppost2l. Сравнение точности исходного float-кода с double-адаптером приведено в разделе 8.

### 4.6. Производительность hunt2

{h2table}

![Цена общего генератора rand](plots/hunt2_perf.png)

Последовательная проверка fix2 находится за его таймером. Здесь сравниваются вычислительные циклы. Новый генератор даёт другую последовательность случайных чисел, поэтому точного совпадения оценок hunt2/fix2 не требую.

### 4.7. Остаточный разброс

После дополнительных повторов разброс выше 10% остался:

{spreadtable}

Конкретные конфигурации и диапазоны сохранены в [spread_over_10.csv](results/spread_over_10.csv). В ряде конфигураций повторения расширили min–max: это выявленный дрейф условий, а не основание отбрасывать первые значения. Особенно короткие запуски 2D-аудита и фаз с малым N чувствительны к запуску команды и планированию. Даже десять повторов не устраняют систематический дрейф; температурный режим и частоты не профилировались. Я не интерпретирую небольшие различия как гарантированные свойства CPU.

## 5. Объяснение расхождений с прогнозом

### 5.1. Победитель и два разных ускорения

Я прогнозировал на 14 потоках порядок atomic → private → reduction → seq → critical. Полученный порядок медиан при N=5000000: {' → '.join(sorted(methods,key=lambda m:t('methods',14,m)))}. Atomic оказался лучшим среди параллельных, но S_seq={seq('methods',14,'atomic'):.2f} вместо 2.2. Для private получилось {seq('methods',14,'private'):.2f} вместо 1.6, reduction — {seq('methods',14,'reduction'):.2f} вместо 1.4, critical — {seq('methods',14,'critical'):.3f} вместо 0.04. Прогноз недооценил скорость последовательного цикла и стоимость синхронизации, обнуления и слияния на короткой задаче.

Одна приватная сетка занимает 8 МиБ; 14 копий — 112 МиБ, 8 — 64 МиБ, 40 — 320 МиБ сверх выходной сетки и координат. Счёт памяти в прогнозе подтвердился как расчёт структуры данных; пиковое потребление процесса я отдельно не профилировал. Обнуление и слияние затрагивают все узлы, даже если сгусток обновляет только часть сетки. На длинной серии эта фиксированная относительно N цена лучше окупается: S_seq private(14)={seq('methods_long',14,'private'):.2f}, reduction(14)={seq('methods_long',14,'reduction'):.2f}, atomic(14)={seq('methods_long',14,'atomic'):.2f}.

### 5.2. Почему critical проигрывает atomic; связь с CUDA

На 14 потоках T_critical/T_atomic={t('methods',14,'critical')/t('methods',14,'atomic'):.2f}. Critical допускает внутрь только один поток для любого узла сетки, даже когда частицы обновляют непересекающиеся адреса. Atomic защищает отдельное обновление и позволяет независимым адресам обслуживаться параллельно, хотя конфликты кэш-линий остаются.

В машинном коде этой сборки atomic double реализован циклом с lock cmpxchg; инструкции сохранены в [cic-assembly.txt](../evidence/hw2-2026-12-08/cic-assembly.txt). Неудачное сравнение требует повторить попытку. На поддерживающих double atomicAdd GPU операция может выполняться специализированной атомарной инструкцией; её цена зависит от архитектуры, размещения памяти и конфликтов адресов. Это объясняет возможное преимущество механизма над CPU-циклом CAS или общей блокировкой, но я не измерял CUDA здесь и не заявляю численного превосходства GPU. Основание по поддержке типов — [NVIDIA CUDA Programming Guide](https://docs.nvidia.com/cuda/pdf/CUDA_C_Programming_Guide.pdf).

### 5.3. Сгусток, кэш-линии и private

При равномерном распределении частицы обновляют большой набор узлов. В узком сгустке потоки чаще претендуют на одни узлы и соседние элементы одной кэш-линии. Для записи линия должна быть доступна ядру с соответствующим правом; конкурирующие обновления вызывают обмен/инвалидации копий и повторения CAS. При σ=0.001 против равномерного atomic замедлился в {t('sigma',14,'atomic','0.001')/t('sigma',14,'atomic','0'):.2f} раза. Число передач линий и повторов CAS не измерялось счётчиками: это объяснение механизма, а не отдельный аппаратный профиль.

Private пишет в собственные сетки, поэтому сужение улучшает локальность без гонок за общий узел. Но INIT и MERGE от ширины почти не зависят. Прогноз T_atomic(0.001)/T_atomic(0.1)=1.8 дал фактически {t('sigma',14,'atomic','0.001')/t('sigma',14,'atomic','0.1'):.2f}; прогноз private=0.8 дал {t('sigma',14,'private','0.001')/t('sigma',14,'private','0.1'):.2f}. Смена варианта также меняет победителя: в варианте 10 на 14 потоках reduction занимает {t('review',14,'reduction',v=10):.6f} с против atomic {t('review',14,'atomic',v=10):.6f} с. Маленькая сетка 64² занимает 32 КиБ на копию; 14 копий — около 448 КиБ, а сгусток усиливает конфликты атомиков. Это наблюдение для другой задачи, а не подмена результатов варианта 7.

### 5.4. Слияние и стек reduction

В моём private слияние распараллелено по выходным узлам. В этой GCC-сборке array reduction содержит вызовы GOMP_atomic_start/end вокруг цикла суммирования приватного массива в общий: в dep_reduction._omp_fn.0 это участок дизассемблирования 0x2f01–0x2f2f. Слияние по очереди под блокировкой объясняет часть отличия от явного параллельного слияния; это особенность исследованной сборки, не требование OpenMP ко всем реализациям. Другие накладные расходы из одной разности времён отдельно не выделяю.

Массивы явного private находятся в куче. Для array reduction GCC выделяет приватные массивы на стеках; увеличение OMP_STACKSIZE относится к рабочим потокам, а основной требует отдельного ulimit. Лимиты подняты в Makefile; намеренный сбой от переполнения стека я не воспроизводил. [Документация OpenMP об OMP_STACKSIZE](https://www.openmp.org/spec-html/6.0/openmpsu19.html) отделяет основной поток от управляемых стеков. Даже без MERGE у private заметны обнуление и освобождение, поэтому назвать весь проигрыш «ценой слияния» было бы неправильно.

### 5.5. Неочевидные точки и округление

Первая особенность — private может замедляться при добавлении потоков: при N=5000000 времена на 4 и 40 потоках равны {t('methods',4,'private'):.6f} и {t('methods',40,'private'):.6f} с. Число копий выросло в десять раз, а полезной работы осталось столько же; команда превысила 20 логических процессоров. Отделить цену памяти от планирования по этим временам нельзя, но предположение об автоматическом ускорении опровергнуто.

Вторая — размер задачи меняет пользу приватизации: S_seq private(14) меняется с {seq('methods',14,'private'):.2f} при 5 млн частиц до {seq('methods_long',14,'private'):.2f} при 200 млн. Фиксированные затраты лучше окупаются при большом числе частиц на узел. Третья — hunt2 с потокобезопасным rand на двух потоках занимает {t('hunt2_perf',2,'hunt2'):.6f} с против {t('hunt2_perf',1,'hunt2'):.6f} с на одном: защита общего состояния не обеспечивает масштабирования и может дать провал. Причины разницы между 2/4/8 потоками нельзя свести к одному типу ядра без профилирования.

В основной 1D-серии напечатанные RESULT всех методов совпали для одинакового N. Это не противоречит неассоциативности double: веса 1D получаются из двоично представимых координат, и накопления в данном диапазоне могут совпасть точно. В 2D произведения весов и другая группировка уже дали расхождения до 9.02e-10 в полноразмерной проверке, ниже допуска. Поэтому последние знаки не обязаны различаться в каждом запуске; требование — совпадение всех узлов с эталоном в заданном допуске. Потеря обновлений из-за гонок и округление проверяются разными средствами.

## 6. Выводы

Я выполнил свежие проверки четырёх стратегий, основные опыты, дополнительную длинную серию и повторения конфигураций с большим разбросом. На варианте 7 при 5 млн частиц команда из 14 потоков не обеспечила прогнозного выигрыша над seq; на 200 млн стоимость приватных сеток лучше окупилась. Прогноз сохранён без изменения.

Атомики чувствительны к концентрации частиц, приватизация — к размеру сетки, обнулению и слиянию. На 8 потоках дополнительные сетки требуют 64 МиБ. Охота дала доказательства гонок в hunt1/4/5/6/7, семантической ошибки без сообщений TSan в hunt3 и проблем масштабирования rand в hunt2. Hunt8 сохранил корректность при своих условиях static.

Аудит показал необходимость отличать float-точность от double-адаптера и учитывать подготовку данных во времени вызова. Остаточный разброс и короткие времена ограничивают точность небольших различий; все исходные измерения сохранены.
'''
body+=f'''

## 7. Охота на гонки

### Вердикты, доказательства и исправления

{verdicts}

TSan сообщает строки конфликтующих операций, а имена переменных устанавливаются по исходнику. Для hunt1 это x/fx, для hunt4 — изменение u при вычислении среднего и обращения к mean; для hunt5 — f при чтении соседей. Полные сообщения, включая стеки и номера строк, находятся в [results/hunt_logs](results/hunt_logs/). Таблица численных ошибок всех запусков — [hunt_numerical.csv](results/hunt_numerical.csv).

**hunt1.** Reduction применяется только к sum и не приватизирует заранее объявленные x/fx. TSan обнаружил гонки даже в запусках с верным интегралом; перенос временных переменных внутрь итерации устраняет общий доступ.

**hunt2.** В glibc общий генератор rand защищён, поэтому сообщений о гонках нет, но его вызовы конкурируют за состояние генератора: [rand.c](https://github.com/bminor/glibc/blob/glibc-2.39/stdlib/rand.c) вызывает __random, а [random.c](https://github.com/bminor/glibc/blob/glibc-2.39/stdlib/random.c) использует общий lock. Индексный генератор fix2 устраняет это состояние; проверка подсчёта использует ту же новую последовательность, а исходные оценки Monte Carlo сравниваются статистически. Для N=100000 стандартная ошибка оценки около {math.sqrt(.7468241328124271*(1-.7468241328124271)/100000):.5f}; точного совпадения с интегралом требовать нельзя.

**hunt3.** Lastprivate возвращает приватную копию потока, которому досталась логически последняя итерация, а не последнюю успешную запись среди всех потоков. У этого потока на данном профиле могут отсутствовать подходящие узлы, и копия остаётся неинициализированной; max-редукция с исходным −1 соответствует задаче поиска максимального индекса.

**hunt4.** Nowait разрешает другим потокам начать вычитание mean до его вычисления, а изменение u может пересечься с чтением при расчёте среднего. Барьер после single завершает обе зависимости; правильный ответ в отдельном запуске гонку не устраняет.

**hunt5.** Даже совпадающее назначение индексов не обеспечило бы готовность f[i−1]/f[i+1] на границе блоков; дополнительно границы двух циклов различаются. Барьер после заполнения f делает соседние значения доступными до вычисления производной.

**hunt6.** Разные записываемые u[i] не означают независимости, поскольку читаются обновляемые соседние элементы. Исправление ordered сохраняет исходный проход слева направо на месте и проверяет весь массив с последовательной рекуррентностью; двухбуферный Jacobi был бы другим алгоритмом. Такое исправление консервативно и не претендует на ускорение.

**hunt7.** Flush только ready не публикует весь массив data и не заменяет корректный протокол чтения/записи флага. Общий барьер в fix7 обеспечивает завершение подготовки до чтения потребителем, включая случай одного фактического потока. Во всех проверенных исходных запусках сумма всё же совпала с N(N−1)/2 — это пример верного ответа при имеющейся гонке.

**hunt8.** Оба статических цикла имеют одинаковое число итераций, одинаковую настройку порции, привязаны к одному parallel-региону и не являются SIMD; зависимость только между одинаковыми индексами. OpenMP 5.0, §2.9.2, таблица 2.5 гарантирует одинаковое распределение, поэтому nowait здесь допустим. Dynamic эту гарантию снимает, и аргумент нельзя переносить на соседние зависимости hunt5.

### Повторы TSan и ограничения динамического анализа

Я выполнил 160 запусков оригиналов: восемь фрагментов × две запрошенные команды × два N (1000 и 100000) × пять повторов. У hunt7 исходный num_threads(2) переопределяет окружение, поэтому дополнительные 10 запусков помеченной копии с num_threads(4) доводят общий объём до 170. Оригинальные файлы не изменены; отдельная копия команды создаётся в build/. Ошибок среды или тайм-аутов в матрице нет.

{hunt_table}

Количество сообщений действительно нестабильно: для hunt4 при p=4,N=100000 получена последовательность {','.join(x['race_reports'] for x in ht[4,'original','4','100000'])}. Для остальных конкретных сочетаний оно могло оставаться одинаковым; число сообщений не равно числу ошибочных численных результатов. Полные последовательности по каждой конфигурации сохранены в [hunt_tsan_summary.csv](results/hunt_tsan_summary.csv).

В этой матрице все фрагменты с установленными гонками получили сообщения во всех своих запусках; случая пропуска известной гонки здесь не наблюдалось. Нулевые отчёты hunt3 не являются пропуском гонки: это ошибка семантики/неинициализированного приватного значения, а hunt2 требует анализа производительности. Численная колонка hunt2 использует широкий статистический порог 6σ, для hunt5 — допуск на дискретизацию, для hunt6 — сравнение checksum с последовательным in-place; эти проверки не заменяют полного анализа массива. Динамический анализатор видит только исполненные обращения при конкретном инструментировании, размерах и расписании. Поэтому отсутствие сообщений при другом входе или непокрытой ветке в общем случае не доказывает отсутствия гонок; синхронизацию нужно обосновывать также по коду и модели памяти.

## 8. Аудит чужой версии

Я использовал неизменённую процедуру cgppost2l Viktor K. Decyk из UCLA PIC-skeleton-codes; точная версия и SHA256 находятся в [review/source.md](review/source.md). Автор накапливает заряд внутри тайла в локальном массиве, а общие граничные узлы защищает atomic. Для проверки адаптер переупаковывает частицы, сворачивает периодические защитные узлы и явно повышает float до double; это отличие не скрывается.

Для исходной float-процедуры я отдельно измерил отклонение от эталона на исходных double-координатах и на тех же координатах после округления до float. N=20000, допуск курса 2.1e-8; результаты — [review_precision.csv](results/review_precision.csv):

{precision_table}

Исходная точность float на этих входах не удовлетворила допуску double даже после исключения ошибки округления координат; это ограничение точности, а не доказательство гонки. Double-адаптер прошёл численные проверки. Отдельные запуски исходной float-процедуры и адаптера под TSan на p=4 для V=9,10 прошли без сообщений; логи — [native-float-tsan.log](../evidence/hw2-2026-12-08/native-float-tsan.log).

На V=10,p=14 медиана custom равна {t('review',14,'custom',v=10):.6f} с против reduction {t('review',14,'reduction',v=10):.6f} с: мой вызов reduction быстрее в {t('review',14,'custom',v=10)/t('review',14,'reduction',v=10):.2f} раза в этой серии. Внешний TIME включает подготовку и выделение буферов; проигрыш полного вызова нельзя целиком приписать ядру. Отсутствующая проверка ограничения локального массива 33×33 и упаковка по максимальному заполнению тайла требуют внимания к размеру тайла и памяти; адаптер использует 16×16. Пиковое RSS и чистое время cgppost2l отдельно не измерены. Оригинал сохранён без правок, готовые чужие показатели скорости не использовались.
'''
(H/'REPORT.md').write_text(prefix+body,encoding='utf-8')
assert forecast((H/'REPORT.md').read_text())==forecast(committed)
# Preserve user-edited descriptions and credit wording.
p=H/'SOURCES.md';s=p.read_text();start=s.index('## Как проверяли');end=s.index('## Что сделано самостоятельно',start)
s=s[:start]+'''## Как проверяли

Свежие GCC/Clang-тесты и TSan с Archer прошли. CIC проверен по всем узлам, в том числе на полном размере и периодических границах; исправления имеют численные проверки. Для оригиналов hunt сохранены 170 запусков с полными логами, численные контрпримеры и отдельный опыт производительности rand. Основные эксперименты и дополнительная длинная серия выполнены после коммита прогноза f1c128f; конфигурации с разбросом выше 10% повторены с сохранением первых значений. Итоговые выводы и ограничения приведены в REPORT.md.

Исходный float-код UCLA отдельно проверен по точности и под TSan; отклонение от допуска double отделено от потери точности координат, а оригинальная процедура сохранена по SHA256. Double-адаптер проверен отдельно. Для объяснения GCC array reduction и atomic сохранён дизассемблированный код. Документация [NVIDIA CUDA Programming Guide](https://docs.nvidia.com/cuda/pdf/CUDA_C_Programming_Guide.pdf) использована для сопоставления механизмов atomicAdd, [OpenMP OMP_STACKSIZE](https://www.openmp.org/spec-html/6.0/openmpsu19.html) — для отделения стеков рабочих потоков от основного, [glibc random.c](https://github.com/bminor/glibc/blob/glibc-2.39/stdlib/random.c) — для проверки общей блокировки генератора. Чужие численные показатели производительности не переносились. При обработке новых измерений и дополнении отчёта использована помощь ChatGPT.

'''+s[end:]
p.write_text(s,encoding='utf-8')
assert hashlib.sha256((H/'review/external.c').read_bytes()).hexdigest()=='30a5a694811467573bacf2f689d515bb25818c207a68956d6d1ec0f19a7ce6da'
print('REPORT_COMPLETE; forecast preserved; repeated configurations',len(repeats))
print('Atomic S_seq14',seq('methods',14,'atomic'),'private long S_seq14',seq('methods_long',14,'private'))
print('Remaining spread >10%',len(remaining))
