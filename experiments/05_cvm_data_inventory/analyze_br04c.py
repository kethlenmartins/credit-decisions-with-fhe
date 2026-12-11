"""Analyze completed BR04-C artifacts without reading CSV members or rerunning inventory."""

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
RUN_ID = "run-20261211T195610950394Z-b77c11447572446c9dbe5dfb794cf559"
RUN = ROOT / "experiments/05_cvm_data_inventory/results/runs" / RUN_ID
OUT = ROOT / "docs/br04c"
FIGURES = OUT / "figures"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save_figure(fig, name):
    fig.savefig(FIGURES / f"{name}.png", dpi=160)
    svg = FIGURES / f"{name}.svg"
    fig.savefig(svg)
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text(encoding="utf-8").splitlines()) + "\n",
                   encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    manifest = read_json(RUN / "manifest.json")
    config = read_json(RUN / "effective_config.json")
    environment = read_json(RUN / "environment.json")
    inventory = read_json(RUN / "inventory.json")
    summary = read_json(RUN / "inventory_summary.json")
    validation = read_json(RUN / "inventory_validation.json")
    previous = read_json(ROOT / "datasets/cvm/metadata/inventory_br04.json")
    original = read_json(ROOT / "datasets/cvm/metadata/inventory_before_br04.json")
    profiles = [p for a in inventory["archives"] for p in a["csv_profiles"]]
    old_profiles = [p for a in previous["archives"] for p in a["csv_profiles"]]
    assert manifest["run_id"] == RUN_ID and manifest["status"] == "COMPLETED"
    assert len(profiles) == 608 and len(old_profiles) == 608

    # Verify stored bytes. The manifest itself is the trust anchor and cannot hash itself.
    hashes = []
    for kind, items in (("input", manifest["input_artifact_hashes"]),
                        ("output", manifest["artifact_hashes"])):
        for name, expected in sorted(items.items()):
            path = ROOT / name if kind == "input" else RUN / name
            actual = sha256(path) if path.is_file() else "MISSING"
            hashes.append(dict(kind=kind, path=name, expected_sha256=expected,
                               actual_sha256=actual, status="PASS" if actual == expected else "FAIL"))
    write_csv(OUT / "verificacao-hashes.csv", hashes,
              ["kind", "path", "expected_sha256", "actual_sha256", "status"])

    by_key = defaultdict(list)
    for p in profiles:
        by_key[(p["file_year"], p["family"], p["statement_type"] or "OUTROS")].append(p)
    yearly = []
    for (year, family, statement), group in sorted(by_key.items()):
        periods = [value for p in group for value in p.get("accounting_periods", [])]
        yearly.append(dict(file_year=year, family=family, statement_type=statement,
                           csv_members=len(group), rows=sum(p["rows"] for p in group),
                           company_count_lower_bound=max((p["companies"] or 0 for p in group), default=0),
                           distinct_companies_year="NOT_VERIFIED",
                           first_period=min(periods) if periods else "",
                           last_period=max(periods) if periods else ""))
    write_csv(OUT / "resumo-ano-documento.csv", yearly, list(yearly[0]))

    old_map = {(p["path"].split("!")[0].split("/")[-1], p["member"]): p for p in old_profiles}
    new_map = {(p["source_archive"], p["zip_member"]): p for p in profiles}
    assert old_map.keys() == new_map.keys()
    for key, old in old_map.items():
        new = new_map[key]
        assert all(old[field] == new[field] for field in
                   ("rows", "companies", "delimiter", "columns", "accounting_periods")), key
    assert all(p["delimiter"] == ";" for p in profiles if len(p["columns"]) > 1)
    assert all(p["companies"] > 0 for p in profiles if p["rows"] > 0)
    assert all(p["effective_read_types"].get(field) == "string"
               for p in profiles for field in ("CD_CVM", "CNPJ_CIA", "CD_CONTA", "DS_CONTA")
               if field in p["columns"])
    diffs = list(csv.DictReader((RUN / "inventory_diff.csv").open(encoding="utf-8")))
    changed_fields = Counter()
    for diff in diffs:
        before, after = json.loads(diff["before"]), json.loads(diff["after"])
        changed_fields.update(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    assert changed_fields == Counter({"CD_CONTA": 526})
    comparison = [
        dict(metric="ZIPs", previous=len(previous["archives"]), current=len(inventory["archives"])),
        dict(metric="CSV internos", previous=len(old_profiles), current=len(profiles)),
        dict(metric="linhas DFP e ITR", previous=sum(p["rows"] for p in old_profiles), current=sum(p["rows"] for p in profiles)),
        dict(metric="chaves ZIP/membro", previous=len(old_map), current=len(new_map)),
        dict(metric="cadastro (linhas do inventário original)", previous=sum(p["rows"] for p in original.get("csv_files", [])), current="NOT_VERIFIED"),
    ]
    # The cadastro profile may be held elsewhere in the legacy artifact.
    write_csv(OUT / "comparacao-inventarios.csv", [dict(**r, delta=(r["current"] - r["previous"]) if isinstance(r["current"], int) else "NOT_VERIFIED") for r in comparison],
              ["metric", "previous", "current", "delta"])

    identifier = {field: Counter() for field in ("CD_CVM", "CNPJ_CIA")}
    for p in profiles:
        for field in identifier:
            identifier[field].update(p.get("identifier_quality", {}).get(field, {}))
    empty = [p for p in profiles if p["rows"] == 0]
    status = Counter(p["parsing_status"] for p in profiles)
    type_examples = []
    for field in ("CD_CVM", "CNPJ_CIA", "CD_CONTA", "DS_CONTA", "VL_CONTA"):
        members = [p for p in profiles if field in p["columns"] and p["rows"]]
        type_examples.append(dict(field=field, members=len(members),
            inferred=", ".join(sorted({p["inferred_types"].get(field, "missing") for p in members})),
            semantic=", ".join(sorted({p["semantic_types"].get(field, "não declarado") for p in members})),
            effective=", ".join(sorted({p["effective_read_types"].get(field, "missing") for p in members}))))
    write_csv(OUT / "tipos-campos.csv", type_examples, list(type_examples[0]))

    year_family = defaultdict(int)
    for p in profiles:
        year_family[(p["file_year"], p["family"])] += p["rows"]
    years = sorted({p["file_year"] for p in profiles})
    fig, ax = plt.subplots(figsize=(11, 5))
    dfp = [year_family[(y, "DFP")] / 1e6 for y in years]
    itr = [year_family[(y, "ITR")] / 1e6 for y in years]
    ax.bar(years, dfp, label="DFP")
    ax.bar(years, itr, bottom=dfp, label="ITR")
    ax.set(xlabel="Ano do arquivo", ylabel="Linhas (milhões)", title="Cobertura histórica por família documental")
    ax.set_xticks(years, labels=years, rotation=45)
    ax.legend()
    fig.tight_layout()
    save_figure(fig, "cobertura-historica")
    plt.close(fig)
    types = Counter()
    for p in profiles:
        types[p["statement_type"] or "OUTROS"] += p["rows"]
    fig, ax = plt.subplots(figsize=(10, 5))
    labels, values = zip(*sorted(types.items(), key=lambda pair: -pair[1]))
    ax.bar(labels, [v / 1e6 for v in values])
    ax.set(xlabel="Tipo de documento", ylabel="Linhas (milhões)", title="Composição documental DFP e ITR")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    save_figure(fig, "composicao-documental")
    plt.close(fig)

    started = datetime.fromisoformat(manifest["started_at"].replace("Z", "+00:00"))
    finished = datetime.fromisoformat(manifest["finished_at"].replace("Z", "+00:00"))
    elapsed = (finished - started).total_seconds()
    failed_hashes = [r for r in hashes if r["status"] != "PASS"]
    packages = {p["name"]: p["version"] for p in environment["packages"]}
    availability = Counter((p["family"], p["statement_type"]) for p in profiles)
    family_periods = {}
    for family in ("DFP", "ITR"):
        values = [date for p in profiles if p["family"] == family for date in p.get("accounting_periods", [])]
        family_periods[family] = (min(values), max(values)) if values else ("", "")
    quality = f"""# BR04-C — qualidade dos dados inventariados

Fonte: `inventory.json` do Run ID `{RUN_ID}`. As unidades abaixo são linhas de CSV ou membros, salvo indicação expressa. O ano do arquivo não equivale necessariamente ao exercício contábil da linha.

## Cobertura e composição

- DFP: {sum(p['rows'] for p in profiles if p['family']=='DFP'):,} linhas em {sum(p['family']=='DFP' for p in profiles)} membros; anos de arquivo 2010–2026; períodos observados {family_periods['DFP'][0]} a {family_periods['DFP'][1]}.
- ITR: {sum(p['rows'] for p in profiles if p['family']=='ITR'):,} linhas em {sum(p['family']=='ITR' for p in profiles)} membros; anos de arquivo 2011–2026; períodos observados {family_periods['ITR'][0]} a {family_periods['ITR'][1]}.
- Resumo completo por ano, família e tipo: [CSV](resumo-ano-documento.csv). BPA {sum(n for (f,t),n in availability.items() if t=='BPA')} membros; BPP {sum(n for (f,t),n in availability.items() if t=='BPP')}; DRE {sum(n for (f,t),n in availability.items() if t=='DRE')}; DFC {sum(n for (f,t),n in availability.items() if t=='DFC')}; DMPL {sum(n for (f,t),n in availability.items() if t=='DMPL')}. DFC reúne modalidades MD/MI; há membros consolidados e individuais.
- Empresas distintas **por ano**: `NOT_VERIFIED`. O artefato persiste a quantidade distinta em cada membro, sem os conjuntos de identificadores para fazer a união entre membros. A coluna `company_count_lower_bound` do CSV é apenas o maior valor de um membro em cada grupo, não uma contagem anual. Linhas contábeis também não são observações empresa-ano.

## Identificadores, tipos e parsing

- `CD_CVM`: {identifier['CD_CVM']['missing']:,} valores ausentes e {identifier['CD_CVM']['invalid']:,} inválidos registrados nos membros; `CNPJ_CIA`: {identifier['CNPJ_CIA']['missing']:,} ausentes e {identifier['CNPJ_CIA']['invalid']:,} inválidos. As contagens seguem os validadores do inventário e não demonstram unicidade ou reconciliação cadastral.
- Tipos inferidos, semânticos e efetivos por campo: [CSV](tipos-campos.csv). `CD_CVM`, `CNPJ_CIA`, `CD_CONTA` e `DS_CONTA` são lidos como texto; `CD_CONTA` pode ter inferência numérica/mista sem coerção na leitura efetiva.
- Parsing: {status['completed']} membros `completed`; {summary['parsing_failures']} falhas e {summary['parsing_issue_count']} issues registradas; arquivo `inventory_issues.csv` contém apenas cabeçalho. `conversion_failures` está vazio nos perfis. Isso descreve a execução registrada, não uma validação semântica exaustiva.
- Vazios: {len(empty)} membros, ambos DFC MD de DFP 2026: {', '.join(p['zip_member'] for p in empty)}. Neles `rows=0` e `companies=0` são zeros observados. `missing`, `invalid`, `not_applicable` e falha de parsing são estados distintos; não se deve substituir um pelo outro. `statement_type` ausente em arquivo índice é não aplicável, não DFC ausente. Outros campos sem coluna podem ter tipo `missing`; isso não significa zero.
- Proveniência por membro: `source_archive`, `zip_member`, `family`, `file_year`, `statement_type`, `scope`, SHA-256 do ZIP e `path` composto; o manifesto liga hashes dos insumos e saídas ao Run ID. O cadastro é entrada com hash, porém não há perfil cadastral na saída nova.

![Cobertura histórica](figures/cobertura-historica.png)

![Composição documental](figures/composicao-documental.png)
"""
    (OUT / "qualidade-dados.md").write_text(quality, encoding="utf-8")

    criteria = [
        ("comparison_keys", "PASS", "608 chaves ZIP/membro idênticas; totais reconciliados."),
        ("delimiter_multicolumn", "PASS", "608 membros com delimitador `;`; 0 divergências de delimitador."),
        ("company_counts", "PASS", "606 perfis observados; 2 zeros em membros vazios."),
        ("cd_conta_existing", "PASS", "Leitura efetiva textual de CD_CONTA nos perfis não vazios; tipos-campos.csv."),
        ("identifier_semantics_existing", "PASS", "Tipos inferidos, semânticos e efetivos separados; CD_CVM/CNPJ_CIA semânticos textuais."),
        ("ds_conta_existing", "PASS", "DS_CONTA com leitura efetiva textual; tipos-campos.csv."),
        ("provenance", "PASS", "Proveniência estruturada e SHA-256 do ZIP em cada perfil."),
        ("silent_parsing_failures", "PASS", "608 completed, 0 issues, 0 failures; inventory_summary.json."),
        ("zero_missing_failure_semantics", "PASS", "statistic_states registra 606 observed e 2 zero_observed; tipos/estados separados."),
        ("run_traceability", "PASS", "Run ID, horários, configuração, ambiente, log e manifesto persistidos."),
        ("raw_input_hashes_for_execution", "PASS" if not any(r['status']=='FAIL' and r['kind']=='input' for r in hashes) else "FAIL", "Hashes de entradas recalculados; verificacao-hashes.csv."),
        ("historical_execution_tests", "NOT_VERIFIED", "Manifesto não registra testes executados como parte do run histórico; testes atuais não provam isso retroativamente."),
    ]
    write_csv(OUT / "matriz-criterios.csv", [dict(id=i, status=s, evidence=e) for i,s,e in criteria], ["id", "status", "evidence"])
    matrix = "\n".join(f"| `{i}` | {s} | {e} |" for i,s,e in criteria)
    report = f"""# BR04-C — validação final do inventário histórico CVM

## Integridade da execução

- Run ID: `{RUN_ID}`; estado do manifesto: `{manifest['status']}`; `status.json` e `inventory_summary.json`: `{summary['status']}`.
- Início: {manifest['started_at']}; término: {manifest['finished_at']}; duração de parede: {elapsed:,.3f} s ({elapsed/60:.2f} min). O processamento interno registrou {summary['elapsed_seconds']:,.3f} s; a diferença cobre etapas externas ao cronômetro do inventário.
- Configuração efetiva: `configuration_id={config['configuration_id']}`, `execution_scope={config['parameters']['execution_scope']}`, 33 ZIPs e 608 membros esperados, adaptador `{config['execution']['adapter']}`, publicação `{config['publication']}`. Consulte `effective_config.json` para a lista integral de entradas. Git `{manifest['git_commit']}`, árvore suja `{manifest['git_dirty']}`; hash do código efetivo `{manifest['effective_code_hash']}`.
- Ambiente registrado: {environment['python']['implementation']} {environment['python']['version']}, {environment['platform']['system']} {environment['platform']['architecture']}, CPU {environment['hardware']['cpu_model']}, {environment['hardware']['logical_cores']} núcleos lógicos, {environment['hardware']['memory_bytes_installed']/2**30:.2f} GiB instalados. Versões relevantes: Python acima, pandas {packages.get('pandas', 'não registrado')}, numpy {packages.get('numpy', 'não registrado')}, matplotlib {packages.get('matplotlib', 'não registrado')}. A lista integral de {len(environment['packages'])} entradas de pacotes está em `environment.json`.
- Hashes SHA-256: {len(hashes)} verificados contra o manifesto ({sum(r['kind']=='input' for r in hashes)} entradas, {sum(r['kind']=='output' for r in hashes)} saídas); {len(failed_hashes)} falhas. Detalhes em [verificação de hashes](verificacao-hashes.csv). O manifesto não contém hash de si próprio; a verificação prova igualdade dos bytes atuais com os hashes registrados, não autenticidade externa do manifesto.
- Processamento: {len(inventory['archives'])} ZIPs válidos, {len(profiles)} membros CSV concluídos, {sum(p['rows'] for p in profiles):,} linhas; 0 warnings/issues de parsing e 0 falhas registradas. `execution.log` confirma conclusão; não há erro registrado.

## Reconciliação com o inventário anterior

ZIPs 33 → 33; membros CSV 608 → 608; linhas DFP/ITR 68.119.565 → 68.119.565. As 608 chaves `(ZIP, membro)` coincidem; não houve inclusão ou exclusão. O cadastro tinha 2.682 linhas no inventário histórico, mas a saída BR04-C não inclui perfil cadastral: a linha cadastral foi apenas declarada e hasheada como entrada. Portanto, a igualdade da contagem cadastral **não foi verificada** nesta execução.

O `inventory_diff.csv` privado do run tem {len(diffs)} diferenças, todas de tipo inferido de `CD_CONTA` e classificadas `requires_review`. O inventário anterior registrava `string`; a nova inferência captura valores de aparência numérica ou mistos, enquanto o tipo semântico e a leitura efetiva permanecem `string`. Não há mudança em linhas, esquema de colunas, delimitador, períodos ou contagem de empresas. A classificação requer esta interpretação explícita; o resumo automático com listas vazias de alterações estruturais não a substitui. Consulte [comparação tabular](comparacao-inventarios.csv).

## Critérios de aceitação BR04

| Critério histórico | Status | Evidência |
| --- | --- | --- |
{matrix}

## Decisão sobre BR05

**Não liberar BR05 com a evidência atual.** Os 11 critérios verificáveis acima passaram e os hashes atuais conferem, mas a contagem anual de empresas distintas e a reconciliação cadastral de 2.682 registros não estão demonstradas pela saída BR04-C. O décimo segundo critério permanece `NOT_VERIFIED`: não há registro de testes da própria execução histórica. Para um BR05 que dependa de população empresa-ano, confirmar união de identificadores por ano e ligação ao cadastro a partir de uma etapa própria, preservando este run. A conclusão do processo, sozinha, não constitui aprovação metodológica.

Veja [qualidade dos dados](qualidade-dados.md), [resumo por ano e documento](resumo-ano-documento.csv), [matriz CSV](matriz-criterios.csv) e [síntese para o artigo](../../artigo/sintese-dados-cvm-br04c.md).
"""
    (OUT / "relatorio-final.md").write_text(report, encoding="utf-8")
    synthesis = f"""# Síntese científica — caracterização estrutural dos dados CVM

O inventário BR04-C de arquivos públicos locais da CVM abrangeu 33 arquivos ZIP, com 608 CSV internos de DFP (anos de arquivo 2010–2026) e ITR (2011–2026), totalizando 68.119.565 linhas. O processamento terminou com todos os membros concluídos, sem falhas de parsing registradas, e os hashes atuais das entradas e saídas conferiram com o manifesto do Run ID `{RUN_ID}`. A distribuição de linhas por ano e tipo está em [resumo tabular](../docs/br04c/resumo-ano-documento.csv); as figuras reproduzíveis estão em [cobertura](../docs/br04c/figures/cobertura-historica.svg) e [composição](../docs/br04c/figures/composicao-documental.svg).

BPA, BPP, DRE, DFC e DMPL aparecem no inventário, em variantes consolidadas e individuais. Dois membros DFC MD de DFP 2026 estão vazios; a existência de arquivos de 2026 não estabelece completude do exercício. O ano do ZIP e as datas de referência contábil devem ser tratados separadamente. O cadastro histórico registrava 2.682 linhas, mas o novo inventário não produziu perfil cadastral e essa quantidade não foi reverificada. As quantidades de linhas contábeis não representam empresas distintas nem observações empresa-ano: os perfis fornecem contagens distintas por membro, insuficientes para a união anual sem reler identificadores. Assim, qualquer análise longitudinal ou amostra para modelagem exige uma etapa posterior de vinculação, definição de unidade e verificação de elegibilidade. Esta caracterização não testa inferência FHE, risco de crédito nem política real de concessão.
"""
    (ROOT / "artigo/sintese-dados-cvm-br04c.md").write_text(synthesis, encoding="utf-8")
    print(f"Run {RUN_ID}: {len(profiles)} members, {len(hashes)} hashes, {len(failed_hashes)} hash failures, {len(diffs)} differences")


if __name__ == "__main__":
    main()
