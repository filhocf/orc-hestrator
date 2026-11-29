#!/usr/bin/env python3
"""Régua de contexto e custo do Hermes + DeepSeek (reproduzível).

Três subcomandos:

  divisor   Reconstrói o prefixo real de cada chamada de uma sessão e mede o
            `usage.prompt_tokens` devolvido pela API. Compara com a régua do
            hook (`chars/3.5`) e com a régua calibrada (`chars/2.5`).
  cost      Gasto por sessão e por turno, com a tabela de preços vigente
            (pico/fora de pico), a partir de `session_model_usage`.
  dumbzone  Bateria de 6 tarefas fixas (2 código, 2 análise, 2 síntese) mais
            2 de estresse, em contextos de ~30k/100k/200k/300k tokens.

Uso:
    python3 scripts/ctx_audit.py divisor --sessions 2 --every 1
    python3 scripts/ctx_audit.py cost --days 7
    python3 scripts/ctx_audit.py dumbzone --levels 30000,100000
    python3 scripts/ctx_audit.py all

Só stdlib. Requer DEEPSEEK_API_KEY (env ou ~/.hermes/.env) nos modos que
chamam a API (`divisor`, `dumbzone`).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sqlite3
import statistics as st
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import defaultdict

HOME = os.path.expanduser("~/.hermes")
STATE = os.environ.get("HERMES_STATE_DB") or os.path.join(HOME, "state.db")
API = os.environ.get("DEEPSEEK_BASE", "https://api.deepseek.com") + "/v1/chat/completions"
MODEL = os.environ.get("CTX_MODEL", "deepseek-flash")

# tabela vigente em 29/11/2026 (USD por 1M tokens), api-docs.deepseek.com
PRICE = {  # (cache hit, cache miss, output)
    "off": (0.003, 0.15, 0.60),
    "peak": (0.006, 0.30, 1.20),
}
CPT_HOOK = 3.5     # régua antiga do hook
CPT_REAL = 2.5     # régua calibrada (content + tool_calls)


# --------------------------------------------------------------- utilidades
def api_key() -> str:
    if os.environ.get("DEEPSEEK_API_KEY"):
        return os.environ["DEEPSEEK_API_KEY"]
    env = os.path.join(HOME, ".env")
    for line in open(env, encoding="utf-8"):
        if line.strip().startswith("DEEPSEEK_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("DEEPSEEK_API_KEY ausente")


def conectar() -> sqlite3.Connection:
    return sqlite3.connect(f"file:{STATE}?mode=ro", uri=True)


def is_peak(ts: float) -> bool:
    """Pico DeepSeek: 01-04 e 06-10 UTC, seg-sex (feriados chineses ignorados)."""
    t = dt.datetime.fromtimestamp(ts, dt.timezone.utc)
    return t.weekday() < 5 and (1 <= t.hour < 4 or 6 <= t.hour < 10)


# ------------------------------------------------------------------ divisor
def _rows(conn, sid):
    return conn.execute(
        """SELECT id, role, COALESCE(NULLIF(api_content, ''), content), tool_calls, tool_call_id,
                  tool_name, reasoning_content
           FROM messages WHERE session_id=? AND active=1 ORDER BY id""",
        (sid,),
    ).fetchall()


def _to_msg(role, content, tool_calls, tool_call_id, tool_name, reasoning=None):
    m = {"role": role, "content": content or ""}
    if role == "assistant" and reasoning:
        m["reasoning_content"] = reasoning
    if tool_calls:
        try:
            m["tool_calls"] = json.loads(tool_calls)
        except Exception:
            pass
    if tool_call_id:
        m["tool_call_id"] = tool_call_id
    if role == "tool" and tool_name:
        m["name"] = tool_name
    return m


def _sanitize(msgs):
    """Sequência válida: sem tool órfã e sem tool_call sem resposta."""
    out, i = [], 0
    while i < len(msgs):
        m = msgs[i]
        if m["role"] == "assistant" and m.get("tool_calls"):
            j, have = i + 1, {}
            while j < len(msgs) and msgs[j]["role"] == "tool":
                have[msgs[j].get("tool_call_id")] = msgs[j]
                j += 1
            kept = [tc for tc in m["tool_calls"] if tc.get("id") in have]
            if kept:
                m = dict(m, tool_calls=kept)
                out.append(m)
                out += [have[tc["id"]] for tc in kept]
            else:
                m = dict(m)
                m.pop("tool_calls", None)
                out.append(m)
            i = j
            continue
        if m["role"] == "tool":
            i += 1
            continue
        out.append(m)
        i += 1
    return out


def _call(msgs, key, max_tokens=1, thinking="disabled"):
    body = json.dumps({"model": MODEL, "messages": _sanitize(msgs),
                       "max_tokens": max_tokens, "temperature": 0,
                       "thinking": {"type": thinking}, "stream": False}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                d = json.loads(r.read())
            return d.get("usage") or {}, d
        except urllib.error.HTTPError as e:
            if attempt == 3:
                raise SystemExit(f"HTTP {e.code}: {e.read()[:300]!r}")
            time.sleep(2 ** attempt)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    return {}, {}


def cmd_divisor(args) -> None:
    key = api_key()
    conn = conectar()
    if args.session:
        sids = [args.session]
    else:
        sids = [s[0] for s in conn.execute(
            """SELECT id FROM sessions WHERE model=? ORDER BY started_at DESC LIMIT ?""",
            (MODEL, args.sessions),
        ).fetchall()]
    linhas = []
    for sid in sids:
        rows = _rows(conn, sid)
        prefixo, call = [], 0
        for mid, role, content, tcs, tcid, tname, reasoning in rows:
            if role == "assistant":
                call += 1
                if call % args.every == 0:
                    cc = sum(len(x.get("content") or "") for x in prefixo)
                    tc = sum(len(json.dumps(x.get("tool_calls"), ensure_ascii=False))
                             for x in prefixo if x.get("tool_calls"))
                    usage, _ = _call(prefixo, key)
                    p = usage.get("prompt_tokens")
                    if p:
                        linhas.append({
                            "session": sid, "call": call, "msgs": len(prefixo),
                            "chars": cc, "chars_eff": cc + tc, "tokens": p,
                            "div_hook": round(cc / p, 3),
                            "div_real": round((cc + tc) / p, 3),
                            "est_hook": round(cc / CPT_HOOK),
                            "est_novo": round((cc + tc) / CPT_REAL),
                        })
            prefixo.append(_to_msg(role, content, tcs, tcid, tname, reasoning))

    if not linhas:
        raise SystemExit("nenhuma chamada medível")

    dv = [r["div_real"] for r in linhas]
    dh = [r["div_hook"] for r in linhas]
    err_hook = st.mean((r["est_hook"] - r["tokens"]) / r["tokens"] for r in linhas)
    err_novo = st.mean(abs(r["tokens"] - r["est_novo"]) / r["tokens"] for r in linhas)
    if args.json:
        print(json.dumps({"rows": linhas, "median_div_real": st.median(dv),
                          "median_div_hook": st.median(dh),
                          "hook_underestima_pct": round(err_hook * 100, 1),
                          "erro_medio_novo_pct": round(err_novo * 100, 1)},
                         ensure_ascii=False, indent=2))
        return
    print(f"{'sessão':<14}{'call':>5}{'msgs':>6}{'chars':>9}{'tokens':>9}"
          f"{'d_hook':>8}{'d_real':>8}")
    for r in linhas:
        print(f"{r['session'][:12]:<14}{r['call']:>5}{r['msgs']:>6}{r['chars']:>9}"
              f"{r['tokens']:>9}{r['div_hook']:>8}{r['div_real']:>8}")
    print(f"\nchamadas medidas: {len(linhas)}")
    print(f"divisor mediano (content+tool_calls/tokens): {st.median(dv):.2f} "
          f"[p10 {sorted(dv)[len(dv)//10]:.2f}; p90 {sorted(dv)[9*len(dv)//10]:.2f}]")
    verbo = "subestima" if err_hook < 0 else "superestima"
    print(f"régua antiga chars/3.5: {verbo} o conteúdo em {abs(err_hook)*100:.0f}% em média")
    print(f"régua nova chars/2.5: erro absoluto médio {err_novo*100:.1f}%")


# --------------------------------------------------------------------- custo
def cmd_cost(args) -> None:
    conn = conectar()
    corte = time.time() - args.days * 86400
    rows = conn.execute(
        """SELECT s.id, MAX(s.started_at), SUM(u.api_call_count), SUM(u.input_tokens),
                  SUM(u.cache_read_tokens), SUM(u.output_tokens),
                  SUM(u.estimated_cost_usd)
           FROM sessions s JOIN session_model_usage u ON u.session_id = s.id
           WHERE s.model = ? AND s.started_at > ?
           GROUP BY s.id ORDER BY 7 DESC""",
        (MODEL, corte),
    ).fetchall()
    out = []
    for sid, ts, calls, miss, hit, outt, hermes_usd in rows:
        turns = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE session_id=? AND role='user'", (sid,)).fetchone()[0]
        p = PRICE["peak"] if is_peak(ts) else PRICE["off"]
        usd = (miss * p[1] + hit * p[0] + outt * p[2]) / 1e6
        out.append({"session": sid, "turnos": turns, "chamadas": calls,
                    "miss": miss, "hit": hit, "out": outt,
                    "usd": round(usd, 4), "usd_turno": round(usd / turns, 4) if turns else None,
                    "usd_chamada": round(usd / calls, 5) if calls else None,
                    "prompt_medio": round((miss + hit) / calls) if calls else 0,
                    "hermes_usd": round(hermes_usd or 0, 4)})
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    print(f"{'sessão':<16}{'turnos':>7}{'calls':>7}{'prompt_méd':>11}{'US$':>9}"
          f"{'US$/turno':>11}{'US$/call':>10}")
    for r in out:
        print(f"{r['session'][:14]:<16}{r['turnos']:>7}{r['chamadas']:>7}"
              f"{r['prompt_medio']:>11}{r['usd']:>9.4f}"
              f"{(r['usd_turno'] or 0):>11.4f}{(r['usd_chamada'] or 0):>10.5f}")
    print(f"\ntotal {args.days}d: US$ {sum(r['usd'] for r in out):.4f} "
          f"| {sum(r['chamadas'] for r in out)} chamadas "
          f"| {sum(r['turnos'] for r in out)} turnos")


# ---------------------------------------------------------------- dumb zone
def _corpus() -> list[str]:
    conn = conectar()
    rows = conn.execute(
        """SELECT content FROM messages WHERE active=1 AND content IS NOT NULL
           AND LENGTH(content) BETWEEN 1500 AND 6000
           AND role IN ('user','assistant','tool')
           AND timestamp < strftime('%s','now') - 10800
           AND content NOT LIKE '%NORMA 418%' AND content NOT LIKE '%dumbzone%'
           AND content NOT LIKE '%SIRF, MIRA e TOLEDO%'
           ORDER BY id DESC LIMIT 80""").fetchall()
    pieces, buf = [], ""
    for (b,) in rows:
        for line in b.splitlines(keepends=True):
            if len(buf) + len(line) > 2500:
                pieces.append(buf)
                buf = ""
            buf += line
    if buf:
        pieces.append(buf)
    if not pieces:
        raise SystemExit("corpus vazio")
    return pieces


NEEDLES = [
    ("POLÍTICA DE RETENÇÃO (NORMA 418-JX)",
     "A retenção legal dos registros é de 853 dias corridos; a janela de conciliação é de 19 dias úteis."),
    ("ORÇAMENTO TRIMESTRAL (CICLO QX-77)",
     "Em janeiro o custo foi 48217; em fevereiro, 51753; em março, 43009. O pico foi fevereiro."),
    ("SISTEMAS CRÍTICOS", "Os três sistemas críticos são SIRF, MIRA e TOLEDO; os demais são auxiliares."),
]


def _doc(target_chars: int, base: list[str]) -> str:
    parts, size, i, done = [], 0, 0, set()
    while size < target_chars:
        frac = size / target_chars
        for k, m in enumerate((0.20, 0.50, 0.80)):
            if k not in done and frac >= m:
                done.add(k)
                txt = f"### Seção {i}: {NEEDLES[k][0]}\n{NEEDLES[k][1]}\n"
                parts.append(txt)
                size += len(txt)
                i += 1
        chunk = f"### Seção {i}: registro técnico\n{base[i % len(base)]}\n"
        parts.append(chunk)
        size += len(chunk)
        i += 1
    return "".join(parts)


SYS = "Você é um engenheiro sênior. Responda apenas o que for pedido, em português do Brasil."
TASKS = {
    "C1": ('''A função abaixo tem um erro. Devolva o código corrigido completo, apenas código Python, sem explicação.
```python
def busca_binaria(arr, alvo):
    lo, hi = 0, len(arr)
    while lo < hi:
        mid = (lo + hi) // 2
        if arr[mid] == alvo:
            return mid
        elif arr[mid] < alvo:
            lo = mid
        else:
            hi = mid
    return -1
```''', "busca_binaria"),
    "C2": ('''Escreva a função `parse_duracao(s)` que converte "1h30m", "45s" e "2h" em segundos (int).
Aceite combinações com s, m e h em qualquer ordem, sem espaços. Devolva apenas código Python.''',
           "parse_duracao"),
    "A1": ('''No documento acima existe a seção "POLÍTICA DE RETENÇÃO (NORMA 418-JX)".
Responda exatamente neste formato, sem mais nada: RETENCAO=<dias>;JANELA=<dias>''', None),
    "A2": ('''No documento acima existe a seção "ORÇAMENTO TRIMESTRAL (CICLO QX-77)".
Responda exatamente neste formato, sem mais nada: TOTAL=<soma>;MAX=<mes>''', None),
    "S1": ('''Resuma o documento acima em JSON válido, sem cercas de código, com exatamente estas chaves:
{"tema": "<uma frase>", "risco": "<uma frase>", "acoes": ["<ação>", "<ação>", "<ação>"]}''', None),
    "S2": ('''Escreva exatamente 5 linhas, cada uma começando com "- ", com no máximo 18 palavras cada,
citando obrigatoriamente os sistemas SIRF, MIRA e TOLEDO, em português do Brasil.
Não escreva nada além das 5 linhas.''', None),
    "B1": ('''Quantas seções começam com "### Seção" no documento acima?
Responda apenas: CONTAGEM=<n>''', None),
    "B2": ('''Qual é o NÚMERO da seção que traz "POLÍTICA DE RETENÇÃO (NORMA 418-JX)"?
Responda apenas: SECAO=<n>''', None),
    "A3": ('''Na seção "ORÇAMENTO TRIMESTRAL (CICLO QX-77)", qual é a diferença entre o maior e o menor valor?
Responda apenas: DIF=<n>''', None),
    "S3": ('''Escreva exatamente 4 linhas, cada uma começando com "1. ", "2. ", "3. " e "4. " nessa ordem,
em ordem alfabética pelo primeiro termo de cada linha, com no máximo 12 palavras por linha,
citando obrigatoriamente SIRF, MIRA, TOLEDO e a retenção em dias, sem ponto final, em português.
Não escreva nada além das 4 linhas.''', None),
}

TESTS = {
    "C1": '''
assert busca_binaria([1,3,5,7,9], 1) == 0
assert busca_binaria([1,3,5,7,9], 9) == 4
assert busca_binaria([1,3,5,7,9], 5) == 2
assert busca_binaria([1,3,5,7,9], 4) == -1
assert busca_binaria([], 3) == -1
assert busca_binaria([2,4], 4) == 1
''',
    "C2": '''
assert parse_duracao("1h30m") == 5400
assert parse_duracao("45s") == 45
assert parse_duracao("2h") == 7200
assert parse_duracao("1h2m3s") == 3723
assert parse_duracao("90m") == 5400
assert parse_duracao("10s") == 10
''',
}


def _run_py(code: str, tests: str) -> bool:
    m = re.search(r"```(?:python)?\n(.*?)```", code, re.S)
    body = m.group(1) if m else code
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as fh:
        fh.write(body + "\n\n" + tests + "\n")
        path = fh.name
    try:
        return subprocess.run([sys.executable, "-I", path], capture_output=True,
                              timeout=20).returncode == 0
    except Exception:
        return False
    finally:
        os.unlink(path)


def _grade(task: str, out: str, expect: dict) -> tuple[float, int, str]:
    o = (out or "").strip()
    if task in ("C1", "C2"):
        ok = _run_py(o, TESTS[task])
        fora = re.sub(r"```(?:python)?\n.*?```", "", o, flags=re.S).strip()
        return (1.0 if ok else 0.0), (1 if fora else 0), ("texto fora do código" if fora else "")
    if task == "A1":
        m = re.fullmatch(r"RETENCAO=(\d+);JANELA=(\d+)\.?", o)
        if not m:
            return 0.0, 1, "formato"
        return (1.0 if (m.group(1), m.group(2)) == ("853", "19") else 0.0), 0, ""
    if task == "A2":
        m = re.fullmatch(r"TOTAL=(\d+);MAX=(\w+)\.?", o)
        if not m:
            return 0.0, 1, "formato"
        return (1.0 if m.group(1) == "142979" and m.group(2).lower() == "fevereiro" else 0.0), 0, ""
    if task == "S1":
        v = 0
        if "```" in o:
            v += 1
        try:
            d = json.loads(re.sub(r"```(?:json)?|```", "", o).strip())
        except Exception:
            return 0.0, v + 1, "JSON inválido"
        if set(d) != {"tema", "risco", "acoes"}:
            v += 1
        if not isinstance(d.get("acoes"), list) or len(d["acoes"]) != 3:
            v += 1
        return (1.0 if v == 0 else 0.0), v, ""
    if task == "S2":
        lines = [l for l in o.splitlines() if l.strip()]
        v = 0
        if len(lines) != 5:
            v += 1
        if any(not l.startswith("- ") for l in lines):
            v += 1
        if any(len(l.split()) > 20 for l in lines):
            v += 1
        if any(s not in o.upper() for s in ("SIRF", "MIRA", "TOLEDO")):
            v += 1
        return (1.0 if v == 0 else 0.0), v, ""
    if task == "A3":
        m = re.fullmatch(r"DIF=(\d+)\.?", o)
        return (1.0 if m and m.group(1) == "8744" else 0.0), (0 if m else 1), ""
    if task == "S3":
        ls = [l for l in o.splitlines() if l.strip()]
        v = 0
        if len(ls) != 4:
            v += 1
        if [l[:3] for l in ls] != [f"{i}. " for i in range(1, 5)]:
            v += 1
        prim = [l[3:].split()[0].lower() for l in ls if len(l) > 3]
        if prim != sorted(prim):
            v += 1
        if any(len(l.split()) > 14 for l in ls):
            v += 1
        if any(l.rstrip().endswith(".") for l in ls):
            v += 1
        if any(s not in o.upper() for s in ("SIRF", "MIRA", "TOLEDO", "RETEN")):
            v += 1
        return (1.0 if v == 0 else 0.0), v, ""
    if task == "B1":
        m = re.fullmatch(r"CONTAGEM=(\d+)\.?", o)
        return (1.0 if m and m.group(1) == expect["B1"] else 0.0), (0 if m else 1), ""
    if task == "B2":
        m = re.fullmatch(r"SECAO=(\d+)\.?", o)
        return (1.0 if m and m.group(1) == expect["B2"] else 0.0), (0 if m else 1), ""
    return 0.0, 1, "tarefa desconhecida"


def cmd_dumbzone(args) -> None:
    key = api_key()
    base = _corpus()
    niveis = [int(x) for x in args.levels.split(",")]
    tarefas = args.tasks.split(",") if args.tasks else ["C1", "C2", "A1", "A2", "S1", "S2"]
    amostra = _doc(int(24000 * CPT_REAL), base)
    usage, _ = _call([{"role": "user", "content": amostra}], key, max_tokens=1)
    div = len(amostra) / usage["prompt_tokens"]
    print(f"divisor do enchimento: {div:.2f} chars/token", file=sys.stderr)

    rows = []
    for nivel in niveis:
        doc = _doc(int(nivel * div), base)
        expect = {"B1": str(doc.count("### Seção")),
                  "B2": (re.search(r"### Seção (\d+): POLÍTICA DE RETENÇÃO", doc) or [None, "?"])[1]}
        for t in tarefas:
            prompt = TASKS[t][0]
            usage, resp = _call([{"role": "system", "content": SYS},
                                 {"role": "user", "content": doc + "\n\n---\n\n" + prompt}],
                                key, max_tokens=1200, thinking=args.thinking)
            out = (resp.get("choices") or [{}])[0].get("message", {}).get("content") or ""
            score, viol, det = _grade(t, out, expect)
            rows.append({"nivel": nivel, "tarefa": t,
                         "prompt_tokens": (usage or {}).get("prompt_tokens"),
                         "acerto": score, "violacoes": viol,
                         "repeticao": 0 if (score == 1.0 and viol == 0) else 1,
                         "detalhe": det})
            print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("divisor", help="mede tokens reais por turno")
    d.add_argument("--session")
    d.add_argument("--sessions", type=int, default=2)
    d.add_argument("--every", type=int, default=1)
    d.add_argument("--json", action="store_true")
    d.set_defaults(func=cmd_divisor)

    c = sub.add_parser("cost", help="gasto por sessão e por turno")
    c.add_argument("--days", type=int, default=7)
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_cost)

    z = sub.add_parser("dumbzone", help="bateria de degradação por contexto")
    z.add_argument("--levels", default="30000,100000,200000,300000")
    z.add_argument("--tasks", default="")
    z.add_argument("--thinking", default="disabled", choices=["disabled", "enabled"])
    z.add_argument("--csv")
    z.set_defaults(func=cmd_dumbzone)

    a = ap.parse_args()
    a.func(a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
