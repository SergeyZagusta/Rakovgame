"""Дымовой тест страницы: играет партии случайными кликами в Chromium.

Установка:  pip install playwright && playwright install chromium
Запуск:     python tools/ui_test.py [--games 50]

Ловит ошибки JavaScript, зависания (нет ни кнопок, ни доступных гексов)
и нарушения инвариантов (ресурсы < 0, силы > 10). Код выхода 1 при проблемах.
"""
import argparse, collections, pathlib, random, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = """() => ({
  btn: [...document.querySelectorAll('#card button')].map(b => [b.textContent, b.disabled]),
  can: document.querySelectorAll('.hx.can').length,
  tiles: [...document.querySelectorAll('.tile b')].map(x => +x.textContent),
  pips: document.querySelectorAll('.pip.on').length,
  h3: (document.querySelector('#card h3') || {}).textContent || ''
})"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--games', type=int, default=50)
    ap.add_argument('--seed', type=int, default=1)
    args = ap.parse_args()
    rnd = random.Random(args.seed)
    outcomes, problems, errors = collections.Counter(), [], []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1280, 'height': 800})
        page.emulate_media(reduced_motion='reduce')
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto((ROOT / 'index.html').as_uri())
        page.wait_for_timeout(300)
        games, t0 = 0, time.time()
        while games < args.games and time.time() - t0 < 900:
            s = page.evaluate(STATE)
            if any(v < 0 for v in s['tiles']) or s['pips'] > 10:
                problems.append(('инвариант', s))
            if 'Сыграть снова' in ''.join(t for t, _ in s['btn']):
                games += 1
                outcomes[s['h3'].split(':')[0]] += 1
                page.click('#card button')
                continue
            enabled = [i for i, (_, d) in enumerate(s['btn']) if not d]
            if enabled:
                page.locator('#card button').nth(rnd.choice(enabled)).click()
            elif s['can']:
                page.locator('.hx.can').nth(rnd.randrange(s['can'])).click()
            else:
                page.wait_for_timeout(400)
                if page.evaluate("document.querySelectorAll('#card button:not([disabled]), .hx.can').length") == 0:
                    problems.append(('зависание', s))
                    page.reload()
            page.wait_for_timeout(20)
        browser.close()

    print(f'партий {games}, ошибок JS {len(errors)}, проблем {len(problems)}')
    print('исходы:', dict(outcomes))
    for e in errors[:5]:
        print('JS:', e)
    for pr in problems[:5]:
        print('проблема:', pr[0])
    sys.exit(1 if errors or problems else 0)


if __name__ == '__main__':
    main()
