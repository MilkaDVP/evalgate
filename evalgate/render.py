"""Publish an offline-readable report, raw results, and checksums."""

import json
from hashlib import sha256
from html import escape
from urllib.parse import urlparse


def metric_rows(categories):
    for name, row in categories.items():
        yield (
            f"<tr><th scope='row'>{escape(name)}</th><td>{row['pairs']}</td>"
            f"<td>{row['baseline_correct']}/{row['pairs']}</td>"
            f"<td>{row['candidate_correct']}/{row['pairs']}</td><td>{row['delta_pp']:+.1f}</td>"
            f"<td>{row['regressions']}</td><td>{row['improvements']}</td></tr>"
        )


def show(value):
    return escape(value) if value is not None else "—"


def change_rows(changes):
    for row in changes:
        change = row["change"]
        title = "Регрессия" if change == "regression" else "Улучшение"
        yield (
            f"<tr data-change='{change}'><th scope='row'>{show(row['case_id'])}</th>"
            f"<td>{show(row['category'])}</td><td>{title}</td><td><code>{show(row['expected'])}</code></td>"
            f"<td><code>{show(row['baseline_answer'])}</code></td>"
            f"<td><code>{show(row['candidate_answer'])}</code></td></tr>"
        )


def html(result):
    overall, gate, metadata = (result[key] for key in ("overall", "gate", "provenance"))
    n = overall["pairs"]
    before = overall["baseline_correct"] / n * 100
    after = overall["candidate_correct"] / n * 100
    url = metadata.get("run_url") or ""
    parsed = urlparse(url)
    run = (f'<a href="{escape(url, quote=True)}">Журнал запуска CI ↗</a>'
           if parsed.scheme == "https" and parsed.hostname else "")
    rules = "".join(f"<li>{escape(reason)}</li>" for reason in gate["violations"])
    status = "Пороги пройдены" if gate["status"] == "PASS" else "Пороги превышены"
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EvalGate · парное сравнение</title>
<style>
* {{box-sizing:border-box}}
body {{ margin:0;background:#f6f4eb;color:#182d2d;font:16px/1.55 system-ui,sans-serif }}
main {{ max-width:1100px;margin:auto;padding:32px 22px 56px }}
header {{ display:flex;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid #cbd9ce;padding-bottom:14px }}
a {{ color:#075f52;text-underline-offset:.2em }}
.hero {{ padding-block:56px 30px }}
.hero p {{ max-width:66ch }}
h1 {{font:400 clamp(2.8rem,8vw,5.4rem)/.95 Georgia,serif;letter-spacing:-.06em;margin:12px 0 22px}}
h2 {{font:400 2rem Georgia,serif;letter-spacing:-.03em;margin:0 0 12px}}
.cards {{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:0 0 25px}}
.cards div,section {{ background:#fffdf9;border:1px solid #ced8cc;border-radius:12px;padding:18px }}
dt {{color:#45635a;font-size:.875rem}}
dd {{font:400 1.8rem Georgia,serif;margin:4px 0 0}}
section {{margin-bottom:18px}}
.pass {{border-left:6px solid #08795e}} .block {{border-left:6px solid #af482a}}
.scroller {{overflow-x:auto}}
table {{ border-collapse:collapse;width:100%;text-align:left;font-size:.9rem }}
th,td {{ padding:8px;border-block-end:1px solid #dfe4d9;vertical-align:top }}
thead {{ background:#e9f1e5 }}
td code {{white-space:pre-wrap;overflow-wrap:anywhere;word-break:normal}}
.changes td:nth-child(3) {{font-weight:650}}
[data-change="regression"] td:nth-child(3) {{color:#9e3f26}}
[data-change="improvement"] td:nth-child(3) {{color:#0a6653}}
pre {{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3eb;padding:12px;font-size:.82rem}}
label {{font-weight:600}} select {{font:inherit;margin-left:10px}}
summary {{cursor:pointer}}
@media(max-width:540px){{section{{padding:13px}} header{{align-items:flex-start}} }}
</style>
</head>
<body><main>
<header><strong>EvalGate</strong>{run}</header>
<div class="hero"><h1>Парное сравнение</h1>
<p>Одни и те же кейсы в базовом и новом варианте. Отчёт показывает общий результат и отдельные случаи, в которых качество изменилось.</p></div>
<dl class="cards">
<div><dt>Пар кейсов</dt><dd>{n}</dd></div><div><dt>Базовая точность</dt><dd>{before:.1f}%</dd></div>
<div><dt>Новая точность</dt><dd>{after:.1f}%</dd></div>
<div><dt>Разница</dt><dd>{overall['delta_pp']:+.1f} п. п.</dd></div>
<div><dt>Улучшения / регрессии</dt><dd>{overall['improvements']} / {overall['regressions']}</dd></div>
</dl>
<section class="{gate['status'].lower()}"><h2>{status}</h2>
<p>Допустимое падение точности — {gate['max_drop_pp']:g} п. п.
Доля регрессий — {overall['regression_rate_pp']:.2f}% всех пар при пороге {gate['max_regression_pp']:g}%.</p>
{f'<ul>{rules}</ul>' if rules else ''}
<p>Двусторонний точный тест Мак-Немара для изменившихся пар дал p = {overall['mcnemar_exact_p']:.4g}.
Практические пороги применяются независимо от p-значения.</p></section>
<section><h2>Разрезы по категориям</h2><div class="scroller"><table>
<thead><tr><th>Категория</th><th>Кейсы</th><th>База</th><th>Кандидат</th><th>Δ, п. п.</th><th>Регрессии</th><th>Улучшения</th></tr></thead>
<tbody>{''.join(metric_rows(result['categories']))}</tbody></table></div></section>
<section class="changes"><h2>Кейсы с изменившейся оценкой</h2>
<p><label for="filter">Показывать</label><select id="filter"><option value="">Все изменения</option>
<option value="regression">Регрессии</option><option value="improvement">Улучшения</option></select></p>
<div class="scroller"><table><thead><tr><th>Кейс</th><th>Категория</th><th>Изменение</th>
<th>Эталон</th><th>База</th><th>Кандидат</th></tr></thead><tbody>
{''.join(change_rows(result['changes'])) or '<tr><td colspan="6">Оценки всех пар совпали.</td></tr>'}
</tbody></table></div></section>
<section><h2>Входные данные и проверка</h2>
<p><a href="report.json">Отчёт JSON</a> · <a href="changes.jsonl">Изменения JSONL</a> · <a href="SHA256SUMS">Контрольные суммы</a></p>
<details><summary>Происхождение данных и идентификатор коммита</summary>
<pre>{escape(json.dumps(metadata, ensure_ascii=False, indent=2))}</pre></details>
</section>
</main>
<script>
document.getElementById("filter").addEventListener("change", (event) => {{
  for (const row of document.querySelectorAll("[data-change]")) {{
    row.hidden = Boolean(event.target.value && row.dataset.change !== event.target.value);
  }}
}});
</script>
</body></html>
"""


def publish(output, result):
    output.mkdir(parents=True, exist_ok=True)
    files = {
        "report.json": json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        "changes.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in result["changes"]),
        "index.html": html(result),
    }
    hashes = []
    for name, content in files.items():
        data = content.encode()
        target = output / name
        temporary = output / (name + ".tmp")
        temporary.write_bytes(data)
        temporary.replace(target)
        hashes.append(f"{sha256(data).hexdigest()}  {name}\n")
    (output / "SHA256SUMS").write_text("".join(hashes), encoding="utf-8")
