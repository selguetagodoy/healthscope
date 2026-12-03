"""Expose the already published HealthScope datasets as traceable static collections."""

import json
from pathlib import Path

from static_api import make_item, publish

BASE = "https://selguetagodoy.github.io/healthscope/"


def build_api(site: Path):
    def load(name):
        return json.loads((site / name).read_text(encoding="utf-8"))

    def convert(rows, **kwargs):
        return [item for row in rows if (item := make_item(row, **kwargs))]

    sources = load("data/sources.json")
    coverage = load("data/coverage.json")
    events = load("events.json")
    isp = load("data/isp-registry.json")
    epof = load("data/epof.json")
    trials = load("data/clinical-trials.json")
    patents = load("data/patents.json")
    procurement = load("data/procurement.json")
    tenders = load("data/tenders.json")
    budget = load("data/budget-history.json")
    tracker = load("data/legislative-tracker.json")
    stakeholders = load("data/stakeholders.json")
    medications = load("data/medications.json")
    brief = load("data/weekly-brief.json")
    generated = brief.get("generated_at") or tenders.get("checked_at")

    def event(row):
        item = make_item(row, date="date", organization="authority", detail=lambda x: BASE + "fichas/" + x["id"] + "/",
                         fields=("category", "topics", "medication", "source_type", "published"))
        if item:
            item["verification_status"] = row["status"]
        return item

    ev = [item for row in events if row.get("status") == "Verificado" if (item := event(row))]
    legislation = convert(tracker["projects"], key="bulletin", fields=("metric", "metric_label", "next"))
    for item in legislation:
        item["verification_status"] = "Resumen editorial; consultar estado actual del boletín"
    isp_items = convert([{**row, "source_url": isp["source_url"]} for row in isp["rows"]], key="registration", title="name", date="registration_date",
                        organization="holder", fields=("active_ingredients", "legal_control", "sale_condition", "query", "checked_at"))
    for item in isp_items:
        item["source_url"] = isp["source_url"]
        item["verification_status"] = "Muestra parcial consultada al ISP"
    rare = []
    for row in epof["rows"]:
        item = make_item({**row, "id": "ORPHA:" + str(row["code"]), "url": epof["source_url"]},
                         title="name", fields=("code",))
        if item:
            item["verification_status"] = "Nomenclatura documental; no acredita diagnóstico ni cobertura"
            rare.append(item)
    patent_items = convert(patents["rows"], fields=("application", "registration", "ipc", "filing", "grant", "expiration", "applicant", "kind", "country"))
    trial_items = convert(trials["rows"], fields=("type", "phase", "conditions", "interventions", "sponsor", "start", "completion", "cities", "sites_chile", "updated"))
    purchase_items = convert(procurement["rows"], title="product", date="sent", organization="buyer",
                             fields=("order", "tender", "supplier", "period", "quantity", "unit", "currency", "net_line", "status"))
    tender_items = convert(tenders["rows"], key="code", title="name", date="close", organization="buyer",
                           fields=("category", "amount", "status", "close_text"))
    budget_items = convert(budget["rows"], key="id", title="year", fields=("year", "initial_thousand_clp", "income_pct", "expense_pct", "execution_cut"))
    for item in budget_items:
        item["date"] = str(item["attributes"]["year"])
    source_items = convert(sources, title="name", fields=("scope", "kind", "automated", "monitor_format"))
    medicine_items = convert(medications, title="name", date="date", organization="company",
                             fields=("active_ingredient", "event_type", "checked_at"))
    stakeholder_items = convert(stakeholders, title="name", fields=("group", "scope", "channels"))
    def spec(items, source, updated, scope, limitations):
        return dict(items=items, source=source, updated=updated, scope=scope, limitations=limitations)
    collections = {
        "sources": spec(source_items, "Directorio HealthScope", generated, "62 fuentes documentadas", "Frecuencia y disponibilidad varían"),
        "regulations": spec([x for x in ev if x.get("attributes", {}).get("category") == "legislacion"], "Fichas editoriales verificadas", generated, "Selección de novedades normativas", "No es texto consolidado ni consulta jurídica"),
        "legislation": spec(legislation, "Rastreador legislativo editorial", tracker.get("updated"), "Boletines prioritarios", "El estado se actualiza en Cámara o Senado"),
        "medicines": spec(medicine_items, "Selección de medicamentos y alertas", generated, "Noticias farmacéuticas curadas", "No es el registro completo ni implica cobertura"),
        "isp-registry": spec(isp_items, "Consulta parcial del registro ISP", isp.get("checked_at"), isp.get("scope"), "El estado sanitario puede cambiar; comprobar registro ISP"),
        "ges": spec(convert([r for r in coverage if r.get("regime") == "GES"], title="name", fields=("code", "regime", "treatments", "checked_at")), "Catálogo documental de garantías GES", generated, "Problemas de salud incluidos en el catálogo revisado", "No determina elegibilidad ni prestación individual"),
        "ricarte-soto": spec(convert([r for r in coverage if r.get("regime") == "LRS"], title="name", fields=("code", "regime", "treatments", "checked_at")), "Catálogo documental Ley Ricarte Soto", generated, "27 registros de cobertura publicados", "No determina elegibilidad ni disponibilidad de tratamiento"),
        "procurement": spec(purchase_items, "Órdenes de compra de ChileCompra, selección UNSPSC 51", procurement.get("checked_at"), procurement.get("scope"), "No acredita entrega ni existencia para pacientes"),
        "tenders": spec(tender_items, "Índice de licitaciones públicas sanitarias", tenders.get("checked_at"), tenders.get("scope"), "Proceso abierto no equivale a adjudicación"),
        "clinical-trials": spec(trial_items, "ClinicalTrials.gov", trials.get("checked_at"), trials.get("scope"), "Registro de estudio no es autorización sanitaria ni prueba de eficacia"),
        "patents": spec(patent_items, "Datos abiertos de patentes, compilación HealthScope", patents.get("checked_at"), patents.get("scope"), "Estatus documental puede variar; revisar INAPI"),
        "rare-diseases": spec(rare, "Listado DIPRECE de enfermedades poco frecuentes", epof.get("retrieved_at"), "Listado nacional con código ORPHA", "Nomenclatura no equivale a diagnóstico ni derecho de cobertura"),
        "budget": spec(budget_items, "BCN / DIPRES", budget.get("checked_at"), budget.get("scope"), "Presupuesto inicial y ejecución usan bases distintas; 2026 parcial"),
        "stakeholders": spec(stakeholder_items, "Directorio de actores sanitarios", generated, "Instituciones y actores identificados", "Canales y cargos pueden cambiar"),
    }
    return publish(site, BASE, "HealthScope Chile", generated, collections)
