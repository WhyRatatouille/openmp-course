# Паспорт стенда

Кузьмин Дмитрий, вариант 7. Проверено 23 ноября 2026 года, Europe/Moscow.
Характеристики стенда определены при подготовке окружения по данным Windows, WSL и спецификации Intel.

| Параметр | Значение |
|---|---|
| Ноутбук | HUAWEI HKFG-XX |
| Процессор | Intel Core i7-13700H |
| Физические ядра | 14: 6 P-ядер + 8 E-ядер |
| Логические процессоры | 20: 12 на P-ядрах (SMT) + 8 на E-ядрах |
| Сокеты / NUMA WSL | 1 / 1 |
| Кэш L1d физический | 544 КиБ суммарно: WMI CacheType=4, 288 + 256 КиБ |
| Кэш L1i физический | 704 КиБ суммарно: WMI CacheType=3, 192 + 512 КиБ |
| Кэш L2 физический | 11.5 МиБ: 7680 + 4096 КиБ по WMI |
| Кэш L3 | 24 МиБ |
| Частота | WMI: базовая 2400 МГц; Intel: turbo до 5 ГГц; фактическая частота в серии не измерялась |
| ОЗУ Windows | 16890716160 байт ≈ 15.73 ГиБ доступной физической памяти |
| ОЗУ Ubuntu | около 7.6 ГиБ; swap 2 ГиБ |
| ОС хоста | Windows 11 Домашняя для одного языка, 10.0.26300, x64 |
| Среда выполнения | WSL2, Ubuntu 24.04.5 LTS, ядро 6.18.58.1-microsoft-standard-WSL2 |
| Основной компилятор | GCC 13.3.0, gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) |
| Планируемые флаги сборки | -O2 -std=c11 -Wall -Wextra -fopenmp; линковка -lm |
| OpenMP GCC | _OPENMP = 201511 → 4.5; проверено hello |
| Дополнительный компилятор | Clang 18.1.3; для TSan: -g -O1 -std=c11 -fsanitize=thread -fopenmp |
| Archer | /usr/lib/llvm-18/lib/libarcher.so |
| Python / matplotlib | 3.12.3 / 3.6.3 |
| omp_get_num_procs | 20 |
| omp_get_max_threads по умолчанию | 20; во время запусков задаётся OMP_NUM_THREADS |
| Питание для эксперимента | от сети (BatteryStatus=2) |
| Режим для эксперимента | «Оптимальная производительность», подтверждено пользователем и PowerGetEffectiveOverlayScheme: ded574b5-45a0-4f42-8737-46345c09c238 |
| Базовая схема powercfg | «Сбалансированная»; это отдельный параметр от overlay-режима выше |
| Планируемое OpenMP-окружение | OMP_DYNAMIC=FALSE, OMP_PROC_BIND=FALSE; OMP_PLACES и OMP_SCHEDULE не заданы |
| Полоса памяти STREAM | Не измерялась: относится к ДЗ3 |

## Уточнения автоматических паспортов

WSL показывает виртуальную топологию 10 ядер × 2 потока, L1d 480 КиБ и L2 12.5 МиБ. Эти значения нельзя использовать как физическую топологию гибридного CPU: сведения о физических ядрах взяты из Windows и сверены с [Intel](https://www.intel.com/content/www/us/en/products/sku/232128/intel-core-i713700h-processor-24m-cache-up-to-5-00-ghz/specifications.html). На фиксированном числе OpenMP-потоков конкретные P/E-ядра не закреплялись, поэтому их размещение и вклад не установлены экспериментально.

sysinfo.ps1 суммирует кэш инструкций и данных под заголовком L1d; здесь они разделены по WMI CacheType. Для эксперимента выбран Ubuntu GCC; Windows MSYS2 GCC в качестве основного компилятора не используется.

Сопоставление WMI CacheType проверено по [Microsoft Win32_CacheMemory](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-cachememory): Instruction = 3, Data = 4.
