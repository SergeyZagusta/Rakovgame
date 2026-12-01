"""Анализ баланса «Раковской тропы» на симуляторе базовых правил.

Запуск:  python tools/sim/analyze.py [--games 20000]

Печатает:
  1. долю побед, смертей и «бедных» финишей для четырёх стратегий ботов;
  2. как исход зависит от стартового броска;
  3. разнообразие маршрутов и число решений за партию;
  4. сравнение способов запуска «Колоды ночи».

Ограничение: симулятор моделирует базовые правила, фиксированную карту
и раннюю версию колоды. Боссов на карте и перемешивание карты он не знает.
"""
import argparse, collections, math, statistics as st, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sim import BOTS, START, run, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--games', type=int, default=20000)
    n = ap.parse_args().games

    print(f'== Стратегии, {n} партий на бота')
    for b in BOTS:
        r = summary(run(b, n, seed=1))
        print(f'{b.name:11s} победа {r["win"]:.1%}  смерть {r["dead"]:.1%}  '
              f'бедный финиш {r["poor"]:.1%}  очки {r["mean_score"]:.0f}  ходов {r["turns"]:.1f}')

    print('\n== Влияние стартового броска (Осторожный)')
    gs = run(BOTS[2], n, seed=7)
    for lo, hi in [(0, 50), (50, 70), (70, 90), (90, 999)]:
        sub = [g for g in gs if lo <= g.start_score < hi]
        win = sum((not g.dead) and g.score() >= 50 for g in sub) / len(sub)
        print(f'старт {lo}–{hi if hi < 999 else "∞"}: {len(sub)/n:.0%} партий, побед {win:.0%}')
    fin = [g for g in gs if not g.dead]
    r = st.correlation([g.start_score for g in fin], [g.score() for g in fin])
    print(f'старт объясняет {r*r:.0%} разброса итоговых очков')

    routes = collections.Counter(tuple(g.path) for g in gs)
    p = [c / n for c in routes.values()]
    print(f'разных маршрутов {len(routes)}, энтропия {-sum(x*math.log2(x) for x in p):.1f} бит')
    print(f'выборов за партию {st.mean(g.choices for g in gs):.1f}, '
          f'развилок {st.mean(g.branch for g in gs):.1f}')

    print('\n== Колода ночи (Осторожный)')
    for mode in [None, 'd6', 'border', 'third', 'every']:
        r = summary(run(BOTS[2], n, deck=mode, seed=11))
        print(f'{str(mode):7s} карт {r["cards"]:.1f}  выборов {r["choices"]:.1f}  '
              f'победа {r["win"]:.1%}  смерть {r["dead"]:.1%}')


if __name__ == '__main__':
    main()
