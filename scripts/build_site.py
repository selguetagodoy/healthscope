#!/usr/bin/env python3
"""Build static pages and stable event permalinks for GitHub Pages."""
import html
import hashlib
import csv
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "dist"
BASE = "https://selguetagodoy.github.io/healthscope/"
MODULES = {"buscar":("global-results","Búsqueda transversal"),"semana":("weekly","La semana en salud"),"mes":("monthly","El mes en salud"),"compras-farmaceuticas":("bulk-procurement","Compras farmacéuticas"),"presupuesto":("bulk-budget","Presupuesto sanitario histórico"),"ensayos-clinicos":("bulk-trials","Estudios clínicos en Chile"),"patentes":("bulk-patents","Patentes farmacéuticas"),"medicamentos":("registro-isp","Registro sanitario de medicamentos"),"enfermedades-raras":("epof","Enfermedades poco frecuentes · ORPHA"),"stakeholders":("stakeholders","Stakeholders sanitarios"),"prensa":("prensa","Prensa, redes y comunicados"),"cobertura":("cobertura","Catálogo GES y Ley Ricarte Soto"),"normativa":("normativa","Leyes y proyectos prioritarios"),"actualidad":("actualidad","Actualidad sanitaria"),"radar":("radar","Radar de decisiones"),"farmaceutico":("pharma","Vigilancia farmacéutica"),"compras":("compras","Compras públicas"),"acceso":("acceso","Acceso y cobertura"),"datos":("datos","Datos y presupuesto"),"instituciones":("ecosistema","Instituciones"),"biblioteca":("investigacion","Biblioteca documental"),"fuentes":("fuentes","Fuentes y actualización")}
EDITORIAL_CONTEXT = json.loads("{\"medicamentos\":[\"¿Dónde consultar el registro sanitario de medicamentos en Chile?\",\"El registro del ISP permite comprobar autorizaciones sanitarias de productos farmacéuticos. HealthScope facilita la búsqueda y consulta de información pública, pero el estado de cada producto debe confirmarse en la fuente oficial.\",\"El registro sanitario no acredita por sí solo disponibilidad comercial, compra pública ni cobertura financiera. Verificar principio activo, presentación y estado de la autorización.\",[[\"Registro sanitario ISP\",\"https://www.ispch.gob.cl/anamed/medicamentos/registro-sanitario-de-productos-farmaceuticos/\"]]],\"cobertura\":[\"¿Cómo consultar GES y Ley Ricarte Soto?\",\"La cobertura mediante GES y la Ley Ricarte Soto debe distinguirse de la autorización sanitaria y de las decisiones de compra. El observatorio organiza información documental sobre estos mecanismos.\",\"Consultar los decretos y protocolos vigentes y las condiciones de acceso de cada prestación; una propuesta de incorporación no garantiza cobertura individual.\",[[\"Ministerio de Salud\",\"https://www.minsal.cl/\"],[\"Ley Chile\",\"https://www.bcn.cl/leychile/\"]]],\"compras-farmaceuticas\":[\"¿Dónde consultar las compras públicas de medicamentos en Chile?\",\"Este módulo organiza datos públicos relacionados con adquisición y abastecimiento de medicamentos. La publicación de una licitación, una adjudicación y una entrega efectiva corresponden a etapas distintas.\",\"Comparar montos y precios solo cuando coincidan concentración, presentación, unidad, período y modalidad. Una adjudicación no demuestra disponibilidad efectiva para pacientes.\",[[\"Cenabast\",\"https://www.cenabast.cl/institucion/quienes-somos/\"],[\"Mercado Público\",\"https://www.mercadopublico.cl/\"]]],\"enfermedades-raras\":[\"¿Dónde consultar información sobre enfermedades poco frecuentes en Chile?\",\"El observatorio integra nomenclatura de enfermedades poco frecuentes y fuentes sanitarias para facilitar la consulta documental. Una clasificación no equivale a diagnóstico ni a reconocimiento de una cobertura.\",\"Contrastar nomenclatura y protocolos con sus fuentes originales; para acceso a tratamientos verificar el mecanismo de financiamiento aplicable.\",[[\"DIPRECE\",\"https://diprece.minsal.cl/\"],[\"Orphanet\",\"https://www.orpha.net/\"]]],\"presupuesto\":[\"¿Cómo interpretar el presupuesto sanitario de Chile?\",\"Las series presupuestarias permiten seguir los recursos asignados a políticas y programas sanitarios. Deben distinguirse presupuesto inicial, vigente y ejecución.\",\"Comparar cifras con el mismo período, moneda y perímetro institucional. No confundir una asignación presupuestaria con gasto ejecutado ni con resultados de acceso.\",[[\"Dirección de Presupuestos\",\"https://www.dipres.gob.cl/\"]]],\"ensayos-clinicos\":[\"¿Dónde consultar estudios clínicos en Chile?\",\"El módulo facilita la consulta de información pública sobre estudios clínicos. Los registros describen protocolos y estados reportados por los responsables.\",\"La existencia de un estudio no demuestra eficacia, aprobación comercial ni disponibilidad del tratamiento. Confirmar el estado y los criterios en el registro original.\",[[\"Instituto de Salud Pública\",\"https://www.ispch.gob.cl/\"],[\"ClinicalTrials.gov\",\"https://clinicaltrials.gov/\"]]],\"normativa\":[\"¿Cómo seguir la regulación sanitaria chilena?\",\"HealthScope reúne registros documentales de decisiones y proyectos de interés sanitario. Distingue agenda legislativa, normas vigentes, actos administrativos y comunicación institucional.\",\"Verificar la autoridad competente, fecha, publicación original y estado de tramitación. La inclusión de un asunto en agenda no demuestra aprobación.\",[[\"Ley Chile\",\"https://www.bcn.cl/leychile/\"],[\"Ministerio de Salud\",\"https://www.minsal.cl/\"]]],\"farmaceutico\":[\"¿Cómo consultar alertas y vigilancia farmacéutica en Chile?\",\"El observatorio facilita la revisión de alertas sanitarias y decisiones farmacéuticas de interés público. Las notificaciones de sospecha no acreditan causalidad clínica.\",\"Identificar producto, presentación, lotes cuando corresponda y fecha del acto. Consultar la alerta oficial para las medidas aplicables.\",[[\"Alertas ANAMED\",\"https://www.ispch.gob.cl/categorias-alertas/anamed/\"]]]}")
def editorial_context(page, route):
    if route not in EDITORIAL_CONTEXT:
        return page
    question, scope, method, sources = EDITORIAL_CONTEXT[route]
    links = "".join('<li><a href="'+esc(url)+'">'+esc(label)+'</a></li>' for label,url in sources)
    section = '<section id="topic-reading-guide" class="event-detail"><h2>'+esc(question)+'</h2><p>'+esc(scope)+'</p><h3>Cómo interpretar y verificar la información</h3><p>'+esc(method)+'</p><h3>Fuentes y recursos</h3><ul>'+links+'</ul><p>Autor: <a href="https://selguetagodoy.github.io/">Sebastián Elgueta Godoy</a> · <a href="'+BASE+'METHODOLOGY.md">Metodología editorial</a>. Información documental, no asesoramiento médico.</p></section>'
    return page.replace("</main>",section+"</main>",1)

def esc(v):
    return html.escape(str(v or ""), quote=True)
def write_page(path, text):
    folder = DEST / path
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(text, encoding="utf-8")
def meta(page, title, url, description=None, event=None):
    page = re.sub(r"<title>.*?</title>", "<title>"+esc(title)+" | HealthScope Chile</title>", page, count=1)
    page = re.sub(r'(<link rel="canonical" href=")[^"]+(")', lambda m:m[1]+esc(url)+m[2], page, count=1)
    page = re.sub(r'(<meta property="og:url" content=")[^"]+(")', lambda m:m[1]+esc(url)+m[2], page, count=1)
    page = re.sub(r'(<meta property="og:title" content=")[^"]+(")', lambda m:m[1]+esc(title+" | HealthScope Chile")+m[2], page, count=1)
    description = description or title + " — información pública sobre salud, regulación y acceso en Chile. HealthScope Chile."
    description = " ".join(description.split())
    if len(description) > 165:
        description = description[:162].rsplit(" ", 1)[0] + "…"
    page = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m:m[1]+esc(description)+m[2], page, count=1)
    page = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m:m[1]+esc(description)+m[2], page, count=1)
    graph = {"@context":"https://schema.org","@type":"WebPage","@id":url+"#webpage","url":url,"name":title,"description":description,"inLanguage":"es-CL","isPartOf":{"@id":BASE+"#website"},"creator":{"@id":"https://selguetagodoy.github.io/#person"}}
    if event and event.get("url"):
        graph["citation"] = event["url"]
    page=page.replace("</head>", '<meta name="twitter:title" content="'+esc(title+" | HealthScope Chile")+'"><meta name="twitter:description" content="'+esc(description)+'"><script type="application/ld+json">'+json.dumps(graph,ensure_ascii=True).replace("<","\\u003c")+'</script></head>',1)
    return page
BILINGUAL_GUIDE = json.loads("{\"repo\":\"healthscope\",\"path\":\"scripts/build_site.py\",\"brand\":\"HealthScope Chile\",\"css\":\"assets/styles.css\",\"es\":[\"Guía de inteligencia regulatoria sanitaria en Chile\",\"HealthScope Chile es un observatorio independiente creado por Sebastián Elgueta Godoy. Organiza información pública sobre regulación sanitaria, medicamentos, compras públicas, financiamiento y acceso a tratamientos en Chile.\",\"Cómo utilizar el observatorio\",\"Consultar el radar y los módulos sectoriales, abrir las fichas y verificar institución, fecha, estado editorial y fuente original. Distinguir autorización sanitaria, cobertura financiera, licitación, adjudicación y disponibilidad real. La plataforma no es autoridad sanitaria ni proporciona asesoramiento médico; la cobertura puede ser incompleta.\",\"Áreas de seguimiento\",\"Autor y metodología\"],\"en\":[\"Chile healthcare regulatory intelligence: a guide\",\"HealthScope Chile is an independent observatory created by Sebastián Elgueta Godoy. It organizes public information on healthcare regulation, medicines, public procurement, financing and treatment access in Chile.\",\"How to use the observatory\",\"Use the radar and thematic modules, open individual records and check the institution, date, editorial status and original source. Distinguish regulatory authorization, financial coverage, tenders, awards and actual availability. This platform is not a health authority or a medical advice service; coverage may be incomplete.\",\"Monitoring areas\",\"Author and methodology\"],\"links\":[[\"medicamentos/\",\"Registro sanitario de medicamentos\",\"Medicines and marketing authorization\"],[\"cobertura/\",\"GES y Ley Ricarte Soto\",\"GES and Ricarte Soto high-cost treatment coverage\"],[\"compras-farmaceuticas/\",\"Compras públicas de medicamentos\",\"Public pharmaceutical procurement\"],[\"enfermedades-raras/\",\"Enfermedades poco frecuentes\",\"Rare diseases\"],[\"presupuesto/\",\"Presupuesto sanitario\",\"Healthcare budget\"],[\"ensayos-clinicos/\",\"Ensayos clínicos\",\"Clinical trials\"],[\"normativa/\",\"Regulación sanitaria\",\"Healthcare regulation\"],[\"radar/\",\"Radar documental\",\"Documentary radar\"]],\"method\":\"METHODOLOGY.md\"}")
def build_bilingual_guides(folder):
    cfg = BILINGUAL_GUIDE
    result = []
    for language, route, label_index in (("es-CL","guia/",1),("en","en/",2)):
        en = language == "en"
        title, intro, usage_title, usage, areas, credit = cfg["en" if en else "es"]
        url = BASE + route
        def e(value):
            return esc(value)
        links = "".join('<li><a href="'+e(BASE+item[0])+'">'+e(item[label_index])+'</a></li>' for item in cfg["links"])
        alternate = '<link rel="alternate" hreflang="es-CL" href="'+BASE+'guia/"><link rel="alternate" hreflang="en" href="'+BASE+'en/"><link rel="alternate" hreflang="x-default" href="'+BASE+'guia/">'
        graph = {"@context":"https://schema.org","@type":"WebPage","@id":url+"#webpage","url":url,"name":title,"description":intro,"inLanguage":language,"creator":{"@type":"Person","@id":"https://selguetagodoy.github.io/#person","name":"Sebastián Elgueta Godoy","url":"https://selguetagodoy.github.io/"},"isPartOf":{"@type":"WebSite","@id":BASE+"#website","name":cfg["brand"],"url":BASE}}
        document = '<!doctype html><html lang="'+language+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(title)+' | '+e(cfg["brand"])+'</title><meta name="description" content="'+e(intro)+'"><meta name="robots" content="index,follow"><link rel="canonical" href="'+url+'">'+alternate+'<link rel="describedby" href="'+BASE+'llms.txt"><link rel="stylesheet" href="'+BASE+cfg["css"]+'"><script type="application/ld+json">'+json.dumps(graph,ensure_ascii=True).replace("<","\\u003c")+'</script></head><body><main class="wrap shell" style="max-width:900px;margin:2rem auto;padding:1.5rem"><nav aria-label="Language"><a href="'+BASE+'">'+e(cfg["brand"])+'</a> · <a href="'+BASE+'guia/" lang="es">Español</a> · <a href="'+BASE+'en/" lang="en">English</a></nav><h1>'+e(title)+'</h1><p>'+e(intro)+'</p><h2>'+e(usage_title)+'</h2><p>'+e(usage)+'</p><h2>'+e(areas)+'</h2><ul>'+links+'</ul><h2>'+e(credit)+'</h2><p><a href="https://selguetagodoy.github.io/">Sebastián Elgueta Godoy</a> · <a href="'+BASE+cfg["method"]+'">'+("Methodology (Spanish)" if en else "Metodología")+'</a> · <a href="'+BASE+'llms.txt">llms.txt</a></p><p>'+("The linked monitoring modules are currently in Spanish." if en else "Los módulos de seguimiento están disponibles en español.")+'</p></main></body></html>'
        target=folder/route/"index.html"
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(document,encoding="utf-8")
        result.append(url)
    home=folder/"index.html"
    content=home.read_text(encoding="utf-8")
    if 'id="bilingual-guide-nav"' not in content:
        content=content.replace("</main>",'<section id="bilingual-guide-nav"><p><a href="'+BASE+'guia/">Guía del observatorio</a> · <a href="'+BASE+'en/" lang="en">English guide</a></p></section></main>',1)
        home.write_text(content,encoding="utf-8")
    return result

DATASET_CATALOG = json.loads("{\"repo\":\"healthscope\",\"path\":\"scripts/build_site.py\",\"name\":\"HealthScope Chile\",\"method\":\"METHODOLOGY.md\",\"datasets\":[[\"registro-isp\",\"Muestra de registros sanitarios de medicamentos de Chile\",\"Muestra parcial de consultas al registro sanitario del ISP. No es el registro completo ni garantiza la disponibilidad o cobertura de los medicamentos.\",\"isp-registry.json\",\"medicamentos/\",[\"medicamentos\",\"ISP\",\"registro sanitario\"]],[\"compras-farmaceuticas\",\"Compras públicas farmacéuticas en Chile\",\"Órdenes de compra de la categoría UNSPSC 51 y recuentos de periodos procesados, según el alcance documentado del conjunto. No acredita entrega ni disponibilidad efectiva.\",\"procurement.json\",\"compras-farmaceuticas/\",[\"ChileCompra\",\"compras públicas\",\"medicamentos\"]],[\"ensayos-clinicos\",\"Estudios clínicos registrados con localización en Chile\",\"Estudios observacionales e intervencionales registrados en ClinicalTrials.gov con al menos una localización en Chile. No equivale a autorizaciones del ISP.\",\"clinical-trials.json\",\"ensayos-clinicos/\",[\"ensayos clínicos\",\"ClinicalTrials.gov\"]],[\"enfermedades-poco-frecuentes\",\"Listado documental de enfermedades poco frecuentes de Chile\",\"Compilación del listado nacional de enfermedades poco frecuentes publicado por DIPRECE, con referencias documentales y nomenclatura. No constituye diagnóstico ni prueba de cobertura.\",\"epof.json\",\"enfermedades-raras/\",[\"enfermedades poco frecuentes\",\"EPOF\",\"ORPHA\"]],[\"presupuesto-salud\",\"Serie histórica del presupuesto de salud de Chile\",\"Partida 16, ley inicial en pesos nominales y porcentajes de ejecución publicados por BCN; la ejecución se refiere al presupuesto vigente y los periodos parciales deben distinguirse.\",\"budget-history.json\",\"presupuesto/\",[\"presupuesto\",\"DIPRES\",\"salud\"]]]}")
def build_dataset_catalog(folder):
    cfg=DATASET_CATALOG
    esc_text=esc
    base=BASE+"datasets/"
    person={"@type":"Person","@id":"https://selguetagodoy.github.io/#person","name":"Sebastián Elgueta Godoy","url":"https://selguetagodoy.github.io/"}
    entries=[]
    urls=[]
    def publish(route,title,desc,body,graph):
        url=BASE+route
        payload=json.dumps(graph,ensure_ascii=True).replace("<","\\u003c")
        doc='<!doctype html><html lang="es-CL"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc_text(title)+' | '+esc_text(cfg["name"])+'</title><meta name="description" content="'+esc_text(desc)+'"><link rel="canonical" href="'+url+'"><link rel="stylesheet" href="'+BASE+'assets/styles.css"><script type="application/ld+json">'+payload+'</script></head><body><main class="wrap shell" style="max-width:900px;margin:2rem auto;padding:1.5rem"><nav><a href="'+BASE+'">'+esc_text(cfg["name"])+'</a> · <a href="'+base+'">Catálogo de datos</a></nav>'+body+'</main></body></html>'
        target=folder/route/"index.html"
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(doc,encoding="utf-8")
        urls.append(url)
    for slug,title,description,filename,section,keywords in cfg["datasets"]:
        file=folder/"data"/filename
        if not file.is_file():
            raise ValueError("Dataset distribution missing: "+str(file))
        url=base+slug+"/"
        distribution=BASE+"data/"+filename
        # Metadata describes the published compilation, not ownership of upstream data.
        dataset={"@type":"Dataset","@id":url+"#dataset","name":title,"description":description,"url":url,"inLanguage":"es-CL","keywords":keywords,"spatialCoverage":{"@type":"Place","name":"Chile"},"creator":person,"includedInDataCatalog":{"@id":base+"#catalog"},"distribution":{"@type":"DataDownload","contentUrl":distribution,"encodingFormat":"application/json","contentSize":str(file.stat().st_size)+" bytes"}}
        entries.append({"@id":dataset["@id"],"name":title,"url":url})
        graph={"@context":"https://schema.org","@graph":[dataset,{"@type":"DataCatalog","@id":base+"#catalog","name":"Catálogo de datos de "+cfg["name"],"url":base}]}
        body='<h1>'+esc_text(title)+'</h1><p>'+esc_text(description)+'</p><h2>Acceso y formato</h2><p><a href="'+distribution+'">Consultar archivo JSON</a> · '+str(file.stat().st_size)+' bytes.</p><p><a href="'+BASE+section+'">Explorar el módulo y sus fuentes</a> · <a href="'+BASE+cfg["method"]+'">Metodología</a></p><h2>Autoría y reutilización</h2><p>Compilación: <a href="https://selguetagodoy.github.io/">Sebastián Elgueta Godoy</a>. Citar esta ficha, la fecha de consulta y las fuentes originales identificadas en los datos. Verificar los términos de reutilización de cada fuente; no se declara una licencia común para los materiales de terceros.</p>'
        publish("datasets/"+slug+"/",title,description,body,graph)
    catalog={"@context":"https://schema.org","@type":"DataCatalog","@id":base+"#catalog","name":"Catálogo de datos de "+cfg["name"],"url":base,"creator":person,"dataset":entries}
    body='<h1>Catálogo de datos de '+esc_text(cfg["name"])+'</h1><p>Conjuntos documentales y estadísticos de acceso público, con fichas de alcance, distribución y procedencia.</p><ul>'+''.join('<li><a href="'+x["url"]+'">'+esc_text(x["name"])+'</a></li>' for x in entries)+'</ul><p><a href="'+BASE+cfg["method"]+'">Metodología y límites</a></p>'
    publish("datasets/","Catálogo de datos de "+cfg["name"],"Conjuntos de datos sobre regulación y políticas públicas en Chile.",body,catalog)
    home=folder/"index.html"
    content=home.read_text(encoding="utf-8")
    if 'id="dataset-catalog-link"' not in content:
        home.write_text(content.replace("</main>",'<section id="dataset-catalog-link"><p><a href="'+base+'">Catálogo de datos y archivos descargables</a></p></section></main>',1),encoding="utf-8")
    return urls

def render_monthly(page, records, now):
    """Calendar month archive from the same verified editorial data as the radar."""
    from datetime import date
    from collections import Counter, defaultdict
    months = ("enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre")
    labels = {"legislacion":"Regulación y Congreso","actualidad":"Actualidad sanitaria","farmaceutico":"Vigilancia farmacéutica","compras":"Compras y abastecimiento","acceso":"Acceso y cobertura","datos":"Datos e indicadores","investigacion":"Investigación"}
    groups = defaultdict(list)
    current = now.strftime("%Y-%m")
    groups[current] = []
    for item in records:
        if item.get("status") != "Verificado":
            continue
        try:
            published = date.fromisoformat(item.get("published", ""))
        except (ValueError, TypeError):
            continue
        if published > now.date():
            continue
        groups[published.strftime("%Y-%m")].append(item)
    def month_label(key):
        year, month = key.split("-")
        return months[int(month)-1].capitalize()+" "+year
    keys = sorted(groups, reverse=True)
    chunks = ['<p class="section-deck">Mes calendario según fecha de publicación del registro. Las cifras cuentan fichas verificadas, no decisiones nuevas ni actos vigentes. El mes actual es parcial al '+esc(now.strftime("%d/%m/%Y"))+'.</p>',
              '<div class="filter-row"><label for="monthlySelect">Selecciona un mes</label><select id="monthlySelect">']
    for key in keys:
        chunks.append('<option value="'+esc(key)+'"'+(' selected' if key == current else '')+'>'+esc(month_label(key))+' ('+str(len(groups[key]))+')</option>')
    chunks.append('</select></div>')
    total = 0
    for key in keys:
        rows = sorted(groups[key], key=lambda item: (item.get("published",""),item.get("date",""),item.get("id","")), reverse=True)
        total += len(rows)
        counts = Counter(item.get("category","") for item in rows)
        chunks.append('<details class="policy-card" data-month="'+esc(key)+'"'+(' open' if key == current else '')+'><summary><strong>'+esc(month_label(key))+'</strong> · '+str(len(rows))+' fichas verificadas</summary>')
        chunks.append('<p class="detail-meta">'+esc(" · ".join(labels.get(cat,cat)+": "+str(count) for cat,count in sorted(counts.items())))+'</p>')
        if not rows:
            chunks.append('<p>Sin registros verificados publicados en este mes.</p>')
        else:
            chunks.append('<div class="policy-grid">')
            for item in rows:
                chunks.append('<article class="policy-card"><small>'+esc(item.get("published"))+' · '+esc(labels.get(item.get("category"),item.get("category")))+ '</small><h3>'+esc(item.get("title"))+'</h3><p class="detail-meta">'+esc(item.get("authority"))+' · Fecha del hecho: '+esc(item.get("date"))+'</p><p>'+esc(item.get("summary"))+'</p><p><a class="text-link" href="./fichas/'+esc(item.get("id"))+'/">Leer ficha →</a> · <a href="'+esc(item.get("url"))+'" target="_blank" rel="noopener noreferrer">Fuente original ↗</a></p></article>')
            chunks.append('</div>')
        chunks.append('</details>')
    chunks.append('<p class="section-deck">'+str(total)+' registros verificados en el archivo mensual. El listado se genera automáticamente en cada publicación a partir de events.json.</p>')
    chunks.append('<script>(function(){const s=document.getElementById("monthlySelect");if(!s)return;const rows=Array.from(document.querySelectorAll("[data-month]"));function apply(){rows.forEach(d=>{d.open=d.dataset.month===s.value;d.hidden=d.dataset.month!==s.value})}s.addEventListener("change",apply);apply()})();</script>')
    return page.replace("<!--MONTHLY_CONTENT-->", "\n".join(chunks), 1)

def main():
    if DEST.exists(): shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    for name in ("index.html","events.json","robots.txt","sitemap.xml",".nojekyll","METHODOLOGY.md","SOURCES.md","DATA_DICTIONARY.md"):
        source=ROOT/name
        if source.exists(): shutil.copy2(source,DEST/name)
    for name in ("assets","data"): shutil.copytree(ROOT/name,DEST/name)
    from weekly_brief import make, write, TZ
    from datetime import datetime
    brief=make(datetime.now(TZ))
    # Only public editorial fields; execution diagnostics stay in the repository.
    brief.pop("undated_social",None)
    for source in brief["sources"]:
        source.pop("errors",None)
    write(DEST/"data"/"weekly-brief.json",brief)
    for internal in ("weekly-extra.json","bulk-status.json","editorial-decisions.json"):
        (DEST/"data"/internal).unlink(missing_ok=True)
    monitoring_path=DEST/"data"/"monitoring.json"
    if monitoring_path.exists():
        monitoring=json.loads(monitoring_path.read_text(encoding="utf-8"))
        for source in monitoring.get("sources",[]):
            source.pop("error",None)
        write(monitoring_path,monitoring)
    # Publish a clean data projection, not internal collection placeholders.
    for name in ("isp-registry","procurement","clinical-trials","patents","social-posts"):
        p=DEST/"data"/(name+".json")
        if not p.exists(): continue
        obj=json.loads(p.read_text(encoding="utf-8"))
        rows=obj if isinstance(obj,list) else obj.get("rows",[])
        if isinstance(obj,dict): obj.pop("errors",None)
        for row in rows:
            if row.get("sale_condition")=="No consultada": row["sale_condition"]=""
            if row.get("active_ingredients")=="No informado": row["active_ingredients"]=""
            if row.get("supplier")=="Proveedor no publicado en esta vista": row["supplier"]=""
        write(p,obj)
    p=DEST/"data"/"procurement-lines.csv"
    if p.exists():
        tmp=p.with_suffix(".tmp")
        with p.open(encoding="utf-8-sig",newline="") as src, tmp.open("w",encoding="utf-8-sig",newline="") as dst:
            rd=csv.DictReader(src); writer=csv.DictWriter(dst,fieldnames=rd.fieldnames);writer.writeheader()
            for row in rd:
                if row.get("supplier")=="Proveedor no publicado en esta vista": row["supplier"]=""
                writer.writerow(row)
        tmp.replace(p)
    from editorial_scope import public_press
    pending_path=DEST/"data"/"pending.json"
    if pending_path.exists():
        pending=json.loads(pending_path.read_text(encoding="utf-8"))
        write(pending_path,[r for r in pending if public_press(r)])
    from public_data import prepare, indexes
    prepare(DEST)
    indexes(DEST)
    template=(ROOT/"index.html").read_text(encoding="utf-8")
    # Fingerprint assets so a new edition never loads stale JavaScript.
    def version_asset(match):
        path=match[1]
        digest=hashlib.sha256((ROOT/path).read_bytes()).hexdigest()[:12]
        return path+"?v="+digest
    template=re.sub(r"(assets/[a-zA-Z0-9_-]+\.(?:js|css))(?=\x22)",version_asset,template)
    template=template.replace('"@type":"WebSite","name":"HealthScope Chile"', '"@type":"WebSite","@id":"https://selguetagodoy.github.io/healthscope/#website","name":"HealthScope Chile"',1)
    template=template.replace("</head>", '<link rel="describedby" type="text/plain" href="'+BASE+'llms.txt"></head>', 1)
    from render_weekly import render
    # Retain only the visible top-level sections and the scripts they use.
    specialized={"weekly":"weekly","monthly":"monthly","global-results":"search","registro-isp":"isp-registry","epof":"epof","cobertura":"coverage","stakeholders":"intelligence","prensa":"intelligence","bulk-procurement":"bulk","bulk-budget":"bulk","bulk-trials":"bulk","bulk-patents":"bulk"}
    def prune(page, sections, scripts):
        main=re.search(r'<main id="contenido"[^>]*>.*?</main>',page,re.S)
        if not main:raise ValueError("Main content missing")
        content=main[0]
        parts=list(re.finditer(r'^    <section\b[^\n]*',content,re.M))
        if not parts:raise ValueError("Sections missing")
        out=content[:parts[0].start()]
        for i,m in enumerate(parts):
            match=re.search(r'\bid="([^"]+)"',m[0].split(">",1)[0])
            key=match[1] if match else "observatories"
            end=parts[i+1].start() if i+1<len(parts) else content.rfind("</main>")
            if key in sections:out+=content[m.start():end]
        out+="  </main>"
        page=page[:main.start()]+out+page[main.end():]
        return re.sub(r'<script[^>]*src="[^"]*assets/([a-zA-Z0-9_-]+)\.js(?:\?v=[a-f0-9]+)?"[^>]*></script>',lambda m:m[0] if m[1] in scripts else "",page)
    (DEST/"index.html").write_text(prune(render(template,brief),{"weekly","inicio","tender-banner","actualidad","observatories","citaciones"},{"app","weekly","pharma-search"}),encoding="utf-8")
    sitemap=[BASE]
    for route,(section,title) in MODULES.items():
        page=meta(template,title,BASE+route+"/",description=EDITORIAL_CONTEXT[route][1] if route in EDITORIAL_CONTEXT else None).replace("<head>","<head>\n  <base href=\"../\">",1).replace("<body>",'<body data-view="'+section+'">',1)
        page=re.sub(r'<section ([^>]*\bid="'+re.escape(section)+r'"[^>]*)>',lambda m:'<section '+re.sub(r'class="([^"]*)"',r'class="\1 module-active"',m[1],count=1)+'>',page,count=1)
        page=page.replace('<div id="dataNotice"', '<div class="module-intro"><a href="./">Inicio</a> / '+esc(title)+'</div><div id="dataNotice"',1)
        page=page.replace('href="#contenido"','href="./'+route+'/#contenido"',1)
        if section=="weekly":
            page=render(page,brief,full=True).replace('href="./semana/">Abrir briefing completo →','href="./">Volver al resumen →')
        if section=="monthly":
            page=render_monthly(page,json.loads((ROOT/"events.json").read_text(encoding="utf-8")),datetime.now(TZ))
        page=prune(page,{section},{specialized.get(section,"app"),"pharma-search"})
        # Promote the existing visible module title, preserving its id and aria references.
        def ensure_module_heading(match):
            main=match.group(0)
            if re.search(r"<h1\b",main,re.I):
                return main
            if re.search(r"<h2\b",main,re.I):
                return re.sub(r"<h2\b([^>]*)>(.*?)</h2>",r"<h1\1>\2</h1>",main,count=1,flags=re.S|re.I)
            return main.replace(">","><h1>"+esc(title)+"</h1>",1)
        page=re.sub(r'<main id="contenido"[^>]*>.*?</main>',ensure_module_heading,page,count=1,flags=re.S)
        page=editorial_context(page,route)
        if route=="buscar":
            page=page.replace("</head>", '<meta name="robots" content="noindex,follow"></head>', 1)
        else:
            sitemap.append(BASE+route+"/")
        write_page(route,page)
    events=json.loads((ROOT/"events.json").read_text(encoding="utf-8"))
    for e in events:
        eid=e.get("id","")
        if e.get("status")!="Verificado" or not re.fullmatch(r"[a-z0-9-]+",eid) or urlsplit(e.get("url","")).scheme!="https": continue
        path="fichas/"+eid+"/"; url=BASE+path
        title=esc(e.get("title")); source=esc(e.get("url"))
        page=meta(template,e.get("title"),url,description=e.get("summary"),event=e).replace("<head>","<head>\n  <base href=\"../../\">",1)
        main='<main id="contenido" class="shell"><article class="event-detail"><p class="module-intro"><a href="./">Inicio</a> / <a href="./radar/">Radar</a> / Ficha</p><p class="eyebrow">REGISTRO VERIFICADO · '+esc({"legislacion":"Legislación","farmaceutico":"Farmacéutico","compras":"Compras públicas","acceso":"Acceso","datos":"Datos e indicadores","investigacion":"Investigación"}.get(e.get("category"),e.get("category")))+'</p><h1>'+title+'</h1><p class="detail-meta">Fecha del hecho: '+esc(e.get("date"))+' · Publicación: '+esc(e.get("published"))+' · '+esc(e.get("authority"))+'</p><h2>Hecho documentado</h2><p>'+esc(e.get("summary"))+'</p><h2>Implicancias</h2><p>'+esc(e.get("implications"))+'</p><p class="detail-meta">Medicamento o tema: '+esc(e.get("medication"))+'</p><div class="detail-actions"><a class="button button-dark" href="'+source+'" target="_blank" rel="noopener noreferrer">Fuente original ↗</a><a class="button button-light" href="./radar/">Volver al radar</a></div></article></main>'
        if not e.get("implications"): main=main.replace("<h2>Implicancias</h2><p></p>","")
        if not e.get("medication"): main=main.replace('<p class="detail-meta">Medicamento o tema: </p>',"")
        page=re.sub(r'<main id="contenido".*?</main>',lambda _:main,page,flags=re.S,count=1)
        page=re.sub(r'<script[^>]*src="[^"]*(?:app|coverage|intelligence|epof|isp-registry|bulk|weekly|search)\.js(?:\?v=[a-f0-9]+)?"[^>]*></script>','',page)
        page=page.replace('href="#contenido"','href="'+esc(url)+'#contenido"',1)
        write_page(path,page); sitemap.append(url)
    guide = "# HealthScope Chile\n\n> Observatorio independiente de inteligencia sanitaria y farmacéutica en Chile, creado por Sebastián Elgueta Godoy. Organiza información pública sobre regulación sanitaria, acceso, cobertura GES y Ley Ricarte Soto, medicamentos, compras públicas, financiamiento, estudios clínicos y enfermedades poco frecuentes.\n\nIdioma: español de Chile. No es una autoridad sanitaria ni proporciona asesoramiento médico. No constituye un registro exhaustivo ni garantiza cobertura o elegibilidad clínica.\n\n## Secciones públicas\n\n" + "\n".join("- ["+title+"]("+BASE+route+"/)" for route,(_,title) in MODULES.items() if route!="buscar") + "\n\n## Metodología y fuentes\n\n- [Portada](https://selguetagodoy.github.io/healthscope/)\n- [Metodología editorial](https://selguetagodoy.github.io/healthscope/METHODOLOGY.md)\n- [Fuentes](https://selguetagodoy.github.io/healthscope/SOURCES.md)\n- [Diccionario de datos](https://selguetagodoy.github.io/healthscope/DATA_DICTIONARY.md)\n- [Sitemap](https://selguetagodoy.github.io/healthscope/sitemap.xml)\n- [Repositorio](https://github.com/selguetagodoy/healthscope)\n- [Autor](https://selguetagodoy.github.io/)\n- [TechScope Chile](https://selguetagodoy.github.io/techscope-chile/)\n\nAl citar, conservar la fecha del hecho, la autoridad, el estado editorial y el enlace original. Distinguir hechos verificados, agenda, estimaciones y capturas pendientes. El monitoreo puede presentar demoras o vacíos de cobertura.\n"
    sitemap.extend(build_bilingual_guides(DEST)+build_dataset_catalog(DEST))
    from api_export import build_api
    build_api(DEST)
    sitemap.append(BASE+"developers/")
    home = DEST/"index.html"
    home.write_text(home.read_text(encoding="utf-8").replace("</main>", '<p><a href="'+BASE+'developers/">API pública y guía para desarrolladores</a></p></main>', 1), encoding="utf-8")
    guide += "\n## Guías bilingües\n- [Español]("+BASE+"guia/)\n- [English guide]("+BASE+"en/)\n"
    guide += "\n## Datos descargables\n- [Catálogo de datos]("+BASE+"datasets/)\n"
    guide += "\n## API pública y acceso automatizado\n- [Manifiesto versionado]("+BASE+"api/v1/manifest.json)\n- [Guía para desarrolladores y OpenAPI]("+BASE+"developers/)\n- [Código del servidor MCP de consulta documental](https://github.com/selguetagodoy/techscope-chile/tree/main/regulatory_mcp) (ejecución local; sin endpoint público)\n"
    (DEST/"llms.txt").write_text(guide,encoding="utf-8")
    (DEST/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+esc(u)+'</loc></url>' for u in sitemap)+'</urlset>',encoding="utf-8")
    # Validate generated canonical pages and structured data before deployment.
    from xml.etree import ElementTree as ET
    assert len(sitemap)==len(set(sitemap)), "Duplicate sitemap URLs"
    assert ET.parse(DEST/"sitemap.xml").getroot().tag.endswith("urlset")
    assert (DEST/"llms.txt").stat().st_size>0
    for url in sitemap:
        route=url[len(BASE):]
        target=DEST/route/"index.html"
        document=target.read_text(encoding="utf-8")
        assert '<link rel="canonical" href="'+url+'"' in document, "Canonical mismatch: "+url
        assert 'content="noindex,follow"' not in document, "Noindex page in sitemap: "+url
        for block in re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>',document,re.S):
            json.loads(block)
    print("SEO discovery validation: "+str(len(sitemap))+" canonical pages; JSON-LD and llms.txt checked.")
    print(f"Publicación preparada: {len(MODULES)} módulos, {len(sitemap)-len(MODULES)-1} fichas.")
if __name__=="__main__": main()
