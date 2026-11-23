#!/usr/bin/env python3
"""Build HW1 tables and report from measured CSVs; run from repository root."""
from pathlib import Path
import csv, collections, statistics as st, math, re, subprocess, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
R=Path.cwd(); H=R/'hw1'; D=H/'results'; P=H/'plots'; P.mkdir(exist_ok=True)
def read(name):
 with (D/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def med(xs):return st.median(xs)
def table(head, rows):return '\n'.join(['| '+' | '.join(map(str,head))+' |','|'+'|'.join(['---']*len(head))+'|']+['| '+' | '.join(map(str,r))+' |' for r in rows])
def stats(v):
 m=med(v); return m,min(v),max(v),100*(max(v)-min(v))/m
names=['newton_sched','newton_chunk','newton_scaling','particles','review']
G={}; summary=[]
for name in names+['merge_probe']:
 g=collections.defaultdict(list)
 for x in read(name):
  assert math.isfinite(float(x['time'])) and float(x['time'])>0
  g[(int(x['threads']),x.get('mode',''),x.get('OMP_SCHEDULE',''))].append(float(x['time']))
 for k,v in g.items():
  assert len(v)==5,(name,k,len(v))
  m,lo,hi,spread=stats(v); base=med(g.get((1,k[1],k[2]),v)); speed=base/m
  summary.append([name,*k,len(v),m,lo,hi,spread,speed,speed/k[0]])
 G[name]=g
with (D/'summary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['dataset','threads','mode','schedule','repeats','median_s','min_s','max_s','spread_pct','speedup','efficiency']);w.writerows(summary)
def vals(name,p=40,mode='',sched=''):return G[name][p,mode,sched]
def tm(name,p=40,mode='',sched=''):return med(vals(name,p,mode,sched))
best=(R/'evidence/hw1-repeat/best.txt').read_text().strip()
ps=[1,2,4,6,8,14,20,40]; scheds=['static','static,1','static,16','dynamic,1','dynamic,16','dynamic,256','guided']
chunk=['dynamic,'+str(c) for c in [1,4,16,64,256,1024]]
def onetable(name,ss):
 return table(['Расписание','Медиана, с','Min–max, с','Разброс'],[(s,f'{tm(name,sched=s):.6f}',f'{min(vals(name,sched=s)):.6f}–{max(vals(name,sched=s)):.6f}',f'{stats(vals(name,sched=s))[3]:.1f}%') for s in ss])
threadrows=read('newton_threads'); threadg=collections.defaultdict(list)
for x in threadrows:threadg[x['schedule'],int(x['thread'])].append(x)
def th(s,t,col='time'):return med([float(x[col]) for x in threadg[s,t]])
threadtable=table(['Поток','static: время, с','static: итераций',best+': время, с',best+': итераций'],[(t,f'{th("static",t):.6f}',f'{th("static",t,"work"):.0f}',f'{th(best,t):.6f}',f'{th(best,t,"work"):.0f}') for t in range(40)])
# Every diagnostic repetition must account for exactly the full problem.
for name,total in [('newton_threads',164743999),('particle_threads',None)]:
 grouped=collections.defaultdict(list)
 for x in read(name):grouped[x['kernel'],x['schedule'],x['rep']].append(x)
 for (kernel,s,rep),v in grouped.items():
  assert len(v)==40 and len({x['thread'] for x in v})==40
  assert sum(int(x['work']) for x in v)==(total if total else (191089152 if kernel=='full' else 95544576))
for n in ['newton_sched','newton_chunk','newton_scaling']:
 assert {int(x['result']) for x in read(n)}=={164743999}
oldreport=subprocess.check_output(['git','show','HEAD:hw1/REPORT.md'],text=True)
current=(H/'REPORT.md').read_text(); marker='<!-- template:unfilled: предварительный отчёт; результаты и выводы заполняются после экспериментов -->\n'
prefix=current.removeprefix(marker).split('\n### Фактически выполненные проверки')[0].rstrip()
forecast=lambda t:t.split('## 1. Прогноз\n',1)[1].split('## 2. Стенд',1)[0]
assert forecast(prefix)==forecast(oldreport),'Forecast changed'
# Row costs and per-thread timings.
rows=read('newton_rows'); rowgroups=collections.defaultdict(list)
for x in rows:rowgroups[int(x['static_thread'])].append(x)
work={t:sum(int(x['iterations']) for x in v) for t,v in rowgroups.items()}
expensive=max(work,key=work.get); cheap=min(work,key=work.get)
fig,ax=plt.subplots(2,1,figsize=(11,7),layout='constrained')
ax[0].plot([int(x['row']) for x in rows],[int(x['iterations']) for x in rows],lw=.8)
ax[0].set(xlabel='Row (y increases from 0 to 2)',ylabel='Newton iterations per row',title='Variant 7: work distribution, 4000 x 4000')
ax[1].bar(range(40),[work[t] for t in range(40)],color='#3976a8');ax[1].set(xlabel='Thread under static',ylabel='Total Newton iterations')
fig.savefig(P/'newton_rows.png',dpi=150);plt.close(fig)
fig,ax=plt.subplots(figsize=(11,5),layout='constrained')
for s,offset,color in [('static',-.16,'#3976a8'),(best,.16,'#db792d')]:
 means=[th(s,t) for t in range(40)];lo=[min(float(x['time']) for x in threadg[s,t]) for t in range(40)];hi=[max(float(x['time']) for x in threadg[s,t]) for t in range(40)]
 ax.errorbar([t+offset for t in range(40)],means,yerr=[[m-l for m,l in zip(means,lo)],[h-m for m,h in zip(means,hi)]],fmt='o',ms=3,capsize=2,label=s,color=color)
ax.set(xlabel='Thread',ylabel='Loop time, s',title='Newton: per-thread median and min-max, 40 threads');ax.legend();fig.savefig(P/'newton_threads.png',dpi=150);plt.close(fig)
Image.open(H/'basins.bmp').save(P/'basins.png')
scale=table(['Потоков','static: с','S','E','Лучшее: с','S','E'],[(p,f'{tm("newton_scaling",p,sched="static"):.6f}',f'{tm("newton_scaling",1,sched="static")/tm("newton_scaling",p,sched="static"):.2f}',f'{100*tm("newton_scaling",1,sched="static")/tm("newton_scaling",p,sched="static")/p:.1f}%',f'{tm("newton_scaling",p,sched=best):.6f}',f'{tm("newton_scaling",1,sched=best)/tm("newton_scaling",p,sched=best):.2f}',f'{100*tm("newton_scaling",1,sched=best)/tm("newton_scaling",p,sched=best)/p:.1f}%') for p in ps])
parttable=table(['Потоков']+[m+'/'+s for m in ['full','tri'] for s in ['static','dynamic,16','guided']],[(p,*[f'{tm("particles",p,m,s):.6f}' for m in ['full','tri'] for s in ['static','dynamic,16','guided']]) for p in ps])
revtable=table(['Версия','OMP_SCHEDULE','Медиана, с','Min–max, с'],[(m,s,f'{tm("review",40,m,s):.6f}',f'{min(vals("review",40,m,s)):.6f}–{max(vals("review",40,m,s)):.6f}') for m in ['full','tri','external'] for s in ['static','dynamic,16','guided']])
fig,ax=plt.subplots(figsize=(9,5),layout='constrained')
for m in ['full','tri','external']:
 ss=['static','dynamic,16','guided'];v=[tm('review',40,m,s) for s in ss];ax.plot(ss,v,'o-',label=m)
ax.set(ylabel='Median time, s',title='Audit: same variant 7, 40 threads');ax.legend();fig.savefig(P/'review.png',dpi=150);plt.close(fig)
partrows=read('particle_threads')
def diag(kernel,s,col):
 return med([float(x[col]) for x in partrows if x['kernel']==kernel and x['schedule']==s and x['thread']=='0'])
full=tm('particles',40,'full','static');tri=tm('particles',40,'tri','dynamic,16');fulld=tm('particles',40,'full','dynamic,16')
s14=tm('newton_scaling',1,sched=best)/tm('newton_scaling',14,sched=best)
newtratio=tm('newton_sched',sched='static')/tm('newton_sched',sched=best)
bestpart=min(((tm('particles',p,'tri','dynamic,16'),p) for p in ps))
energy=[float(x['result']) for n in ['particles','review'] for x in read(n)]
spreadrows=[x for x in summary if x[0] in names and x[8]>10]
spreadtable=table(['Серия','Потоков','Версия','Расписание','Разброс'],[(x[0],x[1],x[2] or 'Ньютон',x[3],f'{x[8]:.1f}%') for x in spreadrows])
for n in ['test-gcc','test-clang']:
 log=(R/f'evidence/hw1-fresh-tests/{n}.log').read_text(); vv=[float(x) for x in re.findall(r'RESULT=([0-9.eE+-]+)',log)];assert len(vv)==48 and max(vv)<=1e-10
maxerr=max(float(x) for n in ['test-gcc','test-clang'] for x in re.findall(r'RESULT=([0-9.eE+-]+)',(R/f'evidence/hw1-fresh-tests/{n}.log').read_text()))
fullchecks=__import__("json").loads((R/"evidence/hw1-fresh-tests/full-size.json").read_text())
fullerr=max(x["result"] for x in fullchecks)
body=f'''

### Фактически выполненные проверки и измерения

Для сбора отдельных времён я использовал `tools/collect_threads.py`. Предварительные разделы выше, включая численный прогноз, я оставил без изменения; ниже привожу фактические параметры и результаты.

Я выполнил измерения 24 ноября 2026 года после коммита прогноза `6932274` (01:03:32, Москва). В первой серии на сетке 2000×2000 однопоточное время составило 0.587282 с, однако параллельные расчёты занимали около 0.04–0.05 с. Для основных серий я увеличил сетку до 4000×4000; данные малой сетки сохранил отдельно в `newton_sched_pilot.csv` и `newton_chunk_pilot.csv`. Систему частиц сохранил полной: N=13824.

Первую серию 4000×4000 я сохранил в `results/*_attempt1.csv`. В ней разброс для некоторых конфигураций был больше 10%, поэтому проверил окружение и повторил все четыре эксперимента, а также сравнение внешней версии. Повторная серия находится в основных CSV без суффикса; серии я не смешивал. На каждую конфигурацию приходится один прогрев и пять учитываемых повторов. В `bench.py` порядок конфигураций перемешан, повторы одной конфигурации идут подряд. Эксперименты запускались последовательно, без одновременных замеров разных программ.

Перед повторной серией я заново собрал и проверил код:

```bash
make clean
make CC=gcc WERROR=-Werror all test
make clean
make CC=clang WERROR=-Werror all test
make tsan
make clean
make CC=gcc WERROR=-Werror all analysis-tools
```

Обе сборки дали по 48 успешных проверок: Ньютон 300×300 и частицы 12³ на 1, 2, 4 потоках при пяти расписаниях, а также внешний адаптер на 8³. Число несовпадений Ньютона равно нулю, максимальное относительное расхождение сил/энергии в этих тестах — {maxerr:.3e}, при допуске 1e-10. TSan с Clang и Archer проверил Ньютона 120×120, full/tri на 7³ и внешний адаптер на 6³ на 2 и 4 потоках, без сообщений о гонках. Это динамические проверки конкретных запусков, а не доказательство корректности для любого входа. Логи — в [evidence/hw1-fresh-tests](../evidence/hw1-fresh-tests/).

Дополнительно я выполнил 11 проверок на полном размере: Ньютон 4000×4000 на 40 потоках при static и выбранном расписании, а также full, tri и external на 24³ частицах при 1, 14 и 40 потоках с dynamic,16. Несовпадений Ньютона нет, максимальный относительный остаток частиц — {fullerr:.3e}, ниже 1e-10. Полные результаты — в [full-size.log](../evidence/hw1-fresh-tests/full-size.log).

При измерениях я использовал `OMP_DYNAMIC=FALSE`, `OMP_PROC_BIND=FALSE`, GCC 13.3.0 и `-O2 -std=c11 -Wall -Wextra -fopenmp -lm`. Потоки по физическим ядрам не закреплял. Паспорт и проверка режима питания сохранены в материалах стенда; частоты, температуру и размещение по P/E-ядрам во время каждого повтора я не записывал. Поэтому не приписываю изменения времени одному конкретному аппаратному фактору.

Команды основных экспериментов из `hw1/`:

```bash
export OMP_DYNAMIC=FALSE OMP_PROC_BIND=FALSE
make bench-sched V=7 NX=4000 TMAX=40
make bench-chunk V=7 NX=4000 TMAX=40
make bench-scaling V=7 NX=4000 BEST={best}
make bench-particles V=7
make review-bench V=7 TMAX=40
python3 tools/collect_threads.py --best {best} --nx 4000 --threads 40 --repeat 5
OMP_NUM_THREADS=4 OMP_SCHEDULE={best} ./build/newton 7 800 800 par img
make plots
make tables
```

Лучшее расписание для масштабирования я выбрал после экспериментов 1–2: по медиане объединённых повторов одного расписания в этих двух экспериментах получилось `{best}`. Для расписаний, присутствующих в обоих файлах, это десять повторов, для остальных — пять; это практический выбор по наблюдениям, а не статистическое доказательство превосходства.

Общий `TIME` охватывает вызов вычислительной функции через `omp_get_wtime()`, включая подготовку статистики, запуск команды и редукции. Генерация входных данных, печать, расчёт FNORM и запись картинки не входят в него. В `tri` обнуление общих сил входит в TIME, а в индивидуальное время цикла — нет. Внешний TIME дополнительно включает упаковку данных и выделение/освобождение памяти адаптером. Индивидуальные времена потоков не включают ожидание в конце цикла и итоговую редукцию.

Для таблиц я использовал медиану пяти времён и min–max; для ускорения — S(p)=median(T1)/median(Tp) отдельно для каждой версии и расписания, эффективность E(p)=S(p)/p. Усы на графиках — диапазон наблюдений, а не доверительный интервал. Полная сводка с min–max, разбросом, S и E — [results/summary.csv](results/summary.csv).

## 4. Результаты

### 4.1. Расписания Ньютона, 40 потоков

{onetable('newton_sched',scheds)}

![Расписания Ньютона](plots/newton_sched.png)

### 4.2. Размер порции dynamic, 40 потоков

{onetable('newton_chunk',chunk)}

![Порции dynamic](plots/newton_chunk.png)

Порция измеряется в строках. В эксперименте 1 минимальная медиана у `{min(scheds,key=lambda s:tm('newton_sched',sched=s))}`, в эксперименте 2 — у `{min(chunk,key=lambda s:tm('newton_chunk',sched=s))}`. В первой серии наиболее удачным кандидатом был dynamic,1; смена лидера между сериями показывает чувствительность близких результатов к условиям запуска.

### 4.3. Масштабирование Ньютона

В правой части таблицы использовано `{best}`. База ускорения для static — {tm('newton_scaling',1,sched='static'):.6f} с, для {best} — {tm('newton_scaling',1,sched=best):.6f} с; обе относятся к той же параллельной программе на одном потоке.

{scale}

![Ускорение Ньютона](plots/newton_speedup.png)

![Эффективность Ньютона](plots/newton_eff.png)

### 4.4. full против tri

Медианное время в секундах; интервалы и эффективность для всех 48 конфигураций приведены в summary.csv.

{parttable}

![Время частиц](plots/particles_time.png)

![Ускорение частиц](plots/particles_speedup.png)

На 40 потоках минимальная медиана tri получилась у guided ({tm("particles",40,"tri","guided"):.6f} с), рядом с dynamic,16 ({tm("particles",40,"tri","dynamic,16"):.6f} с); их диапазоны перекрываются. Для проверки исходного численного прогноза ниже сравниваю именно заранее указанные full/static и tri/dynamic,16.

На 40 потоках full/static занял {full:.6f} с, tri/dynamic,16 — {tri:.6f} с: отношение {full/tri:.2f}. Если каждой версии дать dynamic,16, отношение full/tri равно {fulld/tri:.2f}. Сравнивать версии только по ускорению нельзя: у full изначально вдвое больше парных вычислений и другая однопоточная база.

### 4.5. Индивидуальные времена и распределение работы

Для каждого потока я привожу медиану пяти отдельных диагностических запусков; это дополнительная серия, поэтому её времена не обязаны совпадать с таблицей масштабирования. Время указано без завершающего ожидания; число итераций для динамического расписания также приведено как медиана и меняется между запусками. Сумма медиан работы отдельных потоков может отличаться от общего числа итераций, но в каждом исходном повторе сумма равна 164743999.

{threadtable}

![Времена отдельных потоков](plots/newton_threads.png)

Исходные записи каждого повтора находятся в [newton_threads.csv](results/newton_threads.csv), данные частиц — в [particle_threads.csv](results/particle_threads.csv).

### 4.6. Разброс и проверка результатов

Во всех основных и первой основной сериях Ньютона RESULT равен 164743999 независимо от команды и расписания. В повторной серии частиц и внешней версии напечатанная энергия лежит от {min(energy):.15e} до {max(energy):.15e}; относительный размах — {(max(energy)-min(energy))/abs(med(energy)):.3e}. Это согласуется с округлением при изменении порядка суммирования.

После повторения разброс выше 10% остался у следующих конфигураций:

{spreadtable}

Все значения сохранены без удаления выбросов. Для таких точек я ограничиваю выводы диапазоном наблюдений; увеличение числа повторов и контроль частот/размещения потребуются, чтобы надёжно различать близкие расписания. Две серии не дают основания объявлять небольшое преимущество универсальным свойством процессора.

## 5. Объяснение расхождений с прогнозом

### 5.1. Почему static проигрывает на варианте 7

![Бассейны Ньютона, вариант 7](plots/basins.png)

Цвет показывает корень, затемнение — большое число итераций; чёрные точки также включают несошедшиеся точки. На картинке 800×800 видна неоднородная граница бассейнов. Для количественной проверки я отдельно посчитал стоимость каждой строки на основной сетке 4000×4000 неизменённым последовательным эталоном (`tools/row_profile.c`).

![Стоимость строк и блоков static](plots/newton_rows.png)

При static без порции каждому потоку достаётся непрерывный блок из 100 строк. Самый дорогой блок — поток {expensive}, строки {rowgroups[expensive][0]['row']}–{rowgroups[expensive][-1]['row']} ({work[expensive]} итераций), самый дешёвый — поток {cheap}, строки {rowgroups[cheap][0]['row']}–{rowgroups[cheap][-1]['row']} ({work[cheap]}). Отношение объёмов работы — {work[expensive]/work[cheap]:.2f}. Дорогой блок 1100–1199 соответствует y≈0.55–0.60, дешёвый 3600–3699 — y≈1.80–1.85. Это связывает картинку с конкретным распределением строк, но не означает, что именно поток с максимальным числом итераций всегда заканчивает последним: скорость выполнения и планирование также различаются.

В эксперименте расписаний T(static)/T({best})={newtratio:.2f} вместо прогнозных 1.6. Dynamic выдаёт новые строки освободившимся потокам; неодинаковые объёмы их работы при более близких временах завершения показывают приспособление к разной фактической скорости. `static,1` перемешивает дорогие и дешёвые строки без обращения к динамическому планировщику: его отношение к {best} в эксперименте 1 равно {tm('newton_sched',sched='static,1')/tm('newton_sched',sched=best):.2f}. Поэтому циклическое расписание может приблизиться к dynamic, хотя не реагирует на скорость отдельных потоков.

### 5.2. Размер порции и точность прогноза

Я прогнозировал dynamic,4. В повторной серии выбрал {best}; медианы dynamic,1/4/16 в эксперименте 2 равны {tm('newton_chunk',sched='dynamic,1'):.6f}, {tm('newton_chunk',sched='dynamic,4'):.6f}, {tm('newton_chunk',sched='dynamic,16'):.6f} с. Разница худшей и лучшей медианы этой тройки относительно лучшей — {100*(max(tm('newton_chunk',sched=s) for s in chunk[:3])/min(tm('newton_chunk',sched=s) for s in chunk[:3])-1):.1f}%. Их интервалы и различие серий важнее одного названия победителя.

Слишком маленькая порция в общем случае увеличивает число выдач работы: для 4000 строк chunk=1 допускает до 4000 порций, chunk=16 — 250. Однако мои данные не доказывают, что chunk=1 обязательно плох: в первой серии он был лучшим. Слишком большая порция лишает планировщик возможности балансировать: при chunk=1024 всего четыре порции на 40 потоков; медиана {tm('newton_chunk',sched='dynamic,1024'):.6f} с, в {tm('newton_chunk',sched='dynamic,1024')/min(tm('newton_chunk',sched=s) for s in chunk):.2f} раза больше лучшей в эксперименте 2. Здесь ограничение параллелизма видно непосредственно из разбиения.

На 14 потоках ускорение {best} составило {s14:.2f} вместо 7.0. В первой серии dynamic,1 дал на 14 потоках 8.52 и на 20 — 12.92; в повторной серии у выбранного dynamic,16 на 20 потоках ускорение {tm("newton_scaling",1,sched=best)/tm("newton_scaling",20,sched=best):.2f}. Это разные расписания и серии, поэтому различие не трактую как изолированный эффект порции. Прогноз не учитывал точное распределение неодинаковых строк, фактическое размещение потоков и изменение частот; по одним временам отделить эти причины нельзя.

### 5.3. Треугольный цикл, балансировка и память

При static поток 0 получает первые k=ceil(N/p) внешних итераций. Его число пар — k(2N−k−1)/2; доля от N(N−1)/2 равна k(2N−k−1)/(N(N−1)). Для N=13824 и p=40 имею k=346, 4723073 пары из 95544576, то есть 4.943% всей работы при средней доле 2.5%. При делимости N на p оценка близка к 2/p−1/p². Последнему потоку достаётся 59340 пар: почти в 79.6 раза меньше.

В диагностической серии tri/static медианное время потока 0 — {med(float(x['time']) for x in partrows if x['kernel']=='tri' and x['schedule']=='static' and x['thread']=='0'):.6f} с, потока 39 — {med(float(x['time']) for x in partrows if x['kernel']=='tri' and x['schedule']=='static' and x['thread']=='39'):.6f} с. Объём работы совпадает с формулой в каждом повторе, но отношение времён не обязано совпадать с отношением пар из-за различия скорости и планирования. Dynamic,16 уменьшает общий TIME tri на 40 потоках относительно static в {tm('particles',40,'tri','static')/tri:.2f} раза.

Full выполняет 191089152 направленных взаимодействия, tri — 95544576 неупорядоченных пар. У full нет конкурентной записи в F[j], локальные суммы сил хранятся в скалярах; у tri на одну пару приходятся обновления сил двух частиц и итоговое слияние. Поэтому удвоение числа пар не означает точного удвоения времени. В этой серии tri всё же быстрее; это измеренный результат, а не следствие только числа пар.

Три приватных массива double на поток занимают 3×13824×8=331776 байт (324 КиБ). На 40 потоках — 13271040 байт, или 12.65625 МиБ, плюс общие массивы и служебные данные. При слиянии нужно обработать порядок 3Np элементов. Медианная оценка `REGION−LOOP_MAX` для tri/dynamic,16 равна {diag('tri','dynamic,16','overhead_estimate'):.6f} с, для full/dynamic,16 — {diag('full','dynamic,16','overhead_estimate'):.6f} с. Эта разность включает запуск, инициализацию, редукцию и завершающую синхронизацию; вычитать две оценки и объявлять результат чистой ценой слияния нельзя.

Дополнительный контроль `tools/merge_probe.c` явно сливает три массива на поток 100 раз, с прогретыми данными и барьером на каждом повторе. На 40 потоках медиана одного такого слияния — {tm('merge_probe',40):.9f} с, min–max {min(vals('merge_probe',40)):.9f}–{max(vals('merge_probe',40)):.9f} с. Это модель порядка затрат из отдельного опыта, а не измерение сгенерированной GCC редукции внутри tri. Её исходные данные — [merge_probe.csv](results/merge_probe.csv); в коротком контрольном опыте также заметен шум планировщика.

`atomic` на каждую компоненту F[j] потребовал бы до 3×95544576=286633728 защищённых обновлений, даже если защитить только вторую частицу. На деле нужны согласованные защиты и для накоплений в F[i], иначе они конфликтуют с обновлениями других потоков. `critical` вокруг каждой пары сериализовал бы значительную часть цикла. Приватные массивы заменяют синхронизацию на каждой паре одним завершающим слиянием за O(Np), ценой памяти. Отдельную atomic-версию я не измерял, поэтому численного замедления для неё не заявляю.

Для full одинаковая длина внешних итераций не обеспечила оптимальность static: T(dynamic,16)/T(static)={fulld/full:.3f} на 40 потоках, прогноз был 1.05. Динамическое распределение может компенсировать различную фактическую скорость потоков на гибридном CPU; тип ядра каждого потока в этом опыте не определялся.

### 5.4. Округление и неочевидные точки

У Ньютона каждый элемент считается независимо той же функцией, а редукция складывает целые числа без переполнения 64-разрядного long на этой сетке. Поэтому RESULT должен совпадать точно. У энергии и сил double сложение неассоциативно: порядок группировки меняется при другом расписании и числе потоков. Изменение последних знаков само по себе не доказывает гонку; я проверяю допуск относительно последовательного эталона и отдельно запускаю TSan.

Первая особенность — поведение Ньютона при переходе 20→40 потоков. Для {best} медианы равны {tm('newton_scaling',20,sched=best):.6f} и {tm('newton_scaling',40,sched=best):.6f} с, отношение T40/T20={tm('newton_scaling',40,sched=best)/tm('newton_scaling',20,sched=best):.3f}. Увеличение команды сверх 20 логических процессоров не означает удвоения вычислительных ресурсов. Сравнение с первой серией и min–max ограничивает вывод о небольшом выигрыше или проигрыше; фоновые процессы и размещение не контролировались полностью.

Вторая особенность — насыщение tri/dynamic,16: времена на 14, 20 и 40 потоках равны {tm('particles',14,'tri','dynamic,16'):.6f}, {tm('particles',20,'tri','dynamic,16'):.6f}, {tri:.6f} с. Минимальная медиана по исследованному ряду — {bestpart[0]:.6f} с на {bestpart[1]} потоках. При уже коротком вычислении добавление потоков увеличивает долю запуска, редукции и планирования; точную долю каждой причины этот эксперимент не разделяет. Даже если отдельная соседняя точка быстрее, малые различия на плато требуют повторных измерений.

Третья особенность — смена лучшей порции между сериями. Она показывает, почему я сохранил обе серии и min–max, а не представил один удачный запуск как гарантированное ускорение. Межсерийные изменения заметны и у однопоточных баз; поэтому ускорения я считаю внутри одной серии и одного расписания.

### 5.5. Аудит внешней версии

Я перенёс готовое параллельное ядро LJ из `akohlmey/ljmd-c` через отдельный адаптер. Неизменённый оригинал, версия и контрольная сумма описаны в [review/source.md](review/source.md). Это самостоятельная MD-программа с другой исходной постановкой; я сравниваю её ядро после приведения к системе курса без отсечения, а не полную MD-программу напрямую.

{revtable}

![Сравнение внешней версии](plots/review.png)

OMP_SCHEDULE не управляет ручным распределением внутри external, поэтому различия трёх строк external характеризуют повторные запуски и шум, а не три алгоритма расписания. В одной и той же серии review при dynamic,16 external/tri={tm('review',40,'external','dynamic,16')/tm('review',40,'tri','dynamic,16'):.2f}, external/full={tm('review',40,'external','dynamic,16')/tm('review',40,'full','dynamic,16'):.2f}. Часть разницы связана с подготовкой адаптера, которая входит в его TIME; это сравнение полных вызовов, а не только арифметики силы. Проверки корректности и TSan для адаптированного ядра прошли. Подробный разбор и отдельная проверка ограничения исходной программы — в [review/README.md](review/README.md).

## 6. Выводы

Я реализовал три параллельные функции, выполнил свежие проверки GCC, Clang и ThreadSanitizer и сохранил две основные серии измерений с пятью повторами на конфигурацию. Численный прогноз в первом разделе не менял.

Для Ньютона в повторной серии выбрал {best}; ускорение на 14 потоках составило {s14:.2f}. Непрерывное static распределяет неодинаковое число итераций, а циклическое static,1 и dynamic уменьшают дисбаланс. Крупная порция 1024 ограничила расчёт четырьмя порциями независимо от 40 запрошенных потоков.

Для частиц на 40 потоках tri/dynamic,16 быстрее full/static в {full/tri:.2f} раза, а full/dynamic,16 — в {fulld/tri:.2f} раза. Редукция массивов требует около 12.66 МиБ приватных сил на 40 потоках и завершающего слияния; её цена не сводится к одному числу без отдельного профилирования.

Прогноз частично подтвердился: балансировка полезна, tri быстрее full, но лучшее расписание и коэффициенты нужно выбирать по измерениям. Остаточный разброс, смена лидера между сериями и отсутствие контроля частот/температуры ограничивают точность небольших различий. Источники и помощь ChatGPT указаны в SOURCES.md.
'''
(H/'REPORT.md').write_text(prefix+body,encoding='utf-8')
assert forecast((H/'REPORT.md').read_text())==forecast(oldreport)
mk=(H/'Makefile').read_text();mk=re.sub(r'^BEST   \?= .+$','BEST   ?= '+best,mk,flags=re.M);(H/'Makefile').write_text(mk)
source=(H/'SOURCES.md').read_text()
source=source[:source.index('## Как проверяли')]+f'''## Как проверяли

Я сравнил Ньютона с последовательным эталоном поточечно, энергию и силы — с forces_seq при допуске 1e-10. Свежие GCC/Clang-тесты и TSan с Archer прошли; логи — evidence/hw1-fresh-tests. Четыре эксперимента и аудит выполнены на моей машине, по пять повторов и один прогрев; первая и повторная серии сохранены раздельно. Итоги и ограничения приведены в REPORT.md. SHA256 external.c сверена с review/source.md; ошибка вместимости исходного updcells подтверждена сохранённым логом AddressSanitizer, а не только чтением кода.

## Что сделано самостоятельно

В работе использованы собственные замеры на указанном стенде; готовые показатели производительности из внешних источников не переносились. Три параллельные функции, адаптер, сбор диагностики, обработка CSV и текст отчёта подготовлены с помощью ChatGPT. Исходные последовательные эталоны и внешний external.c сохранены без изменения. Личный вклад и помощь инструмента здесь указаны явно; корректность и выводы проверены тестами и сырыми данными, а не утверждениями генератора.
'''
source=source.replace('Наличие этих ограничений установлено чтением исходника, а не заимствованными результатами производительности;','Ограничение числа потоков проверено чтением кода; дефект вместимости дополнительно подтверждён AddressSanitizer;')
(H/'SOURCES.md').write_text(source)
# review/README.md is maintained separately; preserve its detailed audit.

assert hashlib.sha256((H/'review/external.c').read_bytes()).hexdigest()=='eab0cebeffd327c443add1ccba966d9d3a689924af85894397c122d786f2ecc6'
print('Report built; original forecast preserved; all CSV groups contain five measurements.')
print('BEST',best,'S14',s14,'full/tri',full/tri,'residual spread groups',len(spreadrows))