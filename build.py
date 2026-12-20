# -*- coding: utf-8 -*-
"""Generador estático de la web de Luluca Nails.
Ensambla las páginas desde partes comunes (cabecera, pie, scripts) + datos del cliente.
Este es el germen del sistema multi-web: cambiando CLIENT y las imágenes se produce otra web."""
import re, io, sys, json, os

# Directorio de salida = el del propio script (antes estaba cableado a /home/claude/site,
# ruta de un contenedor efimero: el generador no podia ejecutarse fuera de el).
OUT = os.path.dirname(os.path.abspath(__file__)) or "."
SITE_URL = "https://lulucanails.com"

CLIENT = {
  "name": "Luluca Nails",
  "phone_display": "+34 690 06 27 62",
  "tel": "+34690062762",
  "whatsapp": "https://wa.me/34690062762?text=Hola%2C%20quiero%20reservar%20una%20cita%20en%20Luluca%20Nails",
  "email": "info@lulucanails.com",
  "instagram": "https://www.instagram.com/lulucanails",
  "tiktok": "https://www.tiktok.com/@lulucanails",
  "facebook": "https://www.facebook.com/lulucanails",
  "fuen_addr": "Calle Escocia 1, Fuenlabrada, Madrid",
  "fuen_maps": "https://www.google.com/maps/search/?api=1&query=Calle%20Escocia%201%20Fuenlabrada",
  "fuen_cp": "28942",
  "fuen_calle": "Calle Escocia 1",
  "fuen_geo": (40.288493, -3.807728),
  # Humanes (segundo local), con teléfono y WhatsApp propios.
  "huma_addr": "Avenida Campo Hermoso 44, Humanes de Madrid",
  "huma_maps": "https://www.google.com/maps/search/?api=1&query=Avenida%20Campo%20Hermoso%2044%20Humanes%20de%20Madrid",
  "huma_cp": "28970",
  "huma_calle": "Avenida Campo Hermoso 44",
  "huma_geo": (40.2533753, -3.8225692),
  "huma_phone_display": "+34 624 11 08 86",
  "huma_tel": "+34624110886",
}

# ------- Horarios -------
# Fuente unica: los tramos. De aqui sale el texto que lee la clienta ("L-V
# 09:00–20:00 · S 09:00–14:00") y el openingHoursSpecification que lee Google.
# Antes el texto era una cadena a mano y no habia datos para Google; mantener dos
# copias del horario es exactamente como las tres paginas legales se quedaron
# anunciando el horario viejo de Humanes durante dos semanas.
HORARIOS = {
  "fuen": [(("Monday","Tuesday","Wednesday","Thursday","Friday"), "L-V", "09:00", "20:00"),
           (("Saturday",),                                        "S",   "09:00", "14:00")],
  "huma": [(("Monday","Tuesday","Wednesday","Thursday","Friday"), "L-V", "10:00", "20:30"),
           (("Saturday",),                                        "S",   "10:00", "15:00")],
}
def horario_texto(k):
    return " · ".join("%s %s–%s" % (et, a, b) for _, et, a, b in HORARIOS[k])
def horario_schema(k):
    return [{"@type":"OpeningHoursSpecification","dayOfWeek":list(dias),"opens":a,"closes":b}
            for dias, _, a, b in HORARIOS[k]]
CLIENT["fuen_hours"] = horario_texto("fuen")
CLIENT["huma_hours"] = horario_texto("huma")

# Slugs de reservas (cada local a su cuenta de Lanzo)
SLUG_FUEN = "luluca-nails-fuenlabrada"
SLUG_HUMA = "luluca-nails-humanes"
# WhatsApp por local (Humanes tiene número propio)
CLIENT["huma_whatsapp"] = "https://wa.me/34624110886?text=Hola%2C%20quiero%20reservar%20una%20cita%20en%20Luluca%20Nails"

BOOKING_URL = "https://app.lanzo.es/luluca-nails-fuenlabrada"

WA_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M21 12a9 9 0 0 1-13.6 7.7L3 21l1.3-4.4A9 9 0 1 1 21 12z"/></svg>'
CAL_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>'
G_SVG = '<svg viewBox="0 0 48 48" width="16" height="16"><path fill="#4285F4" d="M45.12 24.5c0-1.56-.14-3.06-.4-4.5H24v8.51h11.84c-.51 2.75-2.06 5.08-4.39 6.64v5.52h7.11c4.16-3.83 6.56-9.47 6.56-16.17z"/><path fill="#34A853" d="M24 46c5.94 0 10.92-1.97 14.56-5.33l-7.11-5.52c-1.97 1.32-4.49 2.1-7.45 2.1-5.73 0-10.58-3.87-12.31-9.07H4.34v5.7C7.96 41.07 15.4 46 24 46z"/><path fill="#FBBC05" d="M11.69 28.18C11.25 26.86 11 25.45 11 24s.25-2.86.69-4.18v-5.7H4.34C2.85 17.09 2 20.45 2 24s.85 6.91 2.34 9.88l7.35-5.7z"/><path fill="#EA4335" d="M24 10.75c3.23 0 6.13 1.11 8.41 3.29l6.31-6.31C34.91 4.18 29.93 2 24 2 15.4 2 7.96 6.93 4.34 14.12l7.35 5.7c1.73-5.2 6.58-9.07 12.31-9.07z"/></svg>'

# ------- Reseñas de Google (semilla verbatim + agregado real) -------
# Fuente única. La herramienta de auto-actualización (GitHub Action + Places API)
# reescribe reviews.json con estos mismos campos; la web se renderiza desde ahí.
#
# UN AGREGADO POR SALÓN. Cada local tiene su propia ficha en Google y sus propias
# reseñas; ensenar solo el de Fuenlabrada dejaba fuera a Humanes y, al reves,
# ensenar un unico numero global escondia que Humanes esta en 4,9. Los dos se
# comprobaron a mano en las fichas el 8-10-2026, hasta que la Action tire sola.
# Comprobadas a mano en las dos fichas de Google el 18-12-2026 (la Action sigue sin secreto).
REVIEWS_FUEN = {"rating": 4.6, "count": 136}
REVIEWS_HUMA = {"rating": 5.0, "count": 20}  # ficha de Google, 20-12-2026
REVIEWS_COUNT_TOTAL = REVIEWS_FUEN["count"] + REVIEWS_HUMA["count"]
# Media ponderada por numero de resenas, no la media de las dos medias: con 132 y
# 17 resenas, promediar 4,6 y 4,9 daria 4,75 y seria inflar la nota.
REVIEWS_RATING_TOTAL = round(
    (REVIEWS_FUEN["rating"]*REVIEWS_FUEN["count"] + REVIEWS_HUMA["rating"]*REVIEWS_HUMA["count"])
    / REVIEWS_COUNT_TOTAL, 1)
def _num(x): return ("%g" % x).replace(".", ",")
# La ficha principal sigue siendo la de Fuenlabrada (es la que consulta la Action).
REVIEWS_RATING = REVIEWS_FUEN["rating"]
REVIEWS_COUNT = REVIEWS_FUEN["count"]
REVIEWS_SEED = [
  {"name":"Adriana Sevillano","date":"Hace 3 meses","rating":5,"photo":None,
   "text":"Sitio super recomendable para hacerte las uñas. Trabajan excepcional todas, Laura, Andrea y Jenny, con un trato muy humano y cercano a cada clienta. Te hacen sentir super a gusto desde que entras hasta que te vas."},
  {"name":"Almudena zapatero","date":"Hace 5 meses","rating":5,"photo":None,
   "text":"Empecé a ir a principios de diciembre y no puedo estar más contenta. Ellas son encantadoras y además hacen un trabajo buenísimo. Gracias a ellas me veo las manos mucho más bonitas. Las recomiendo al 100%."},
  {"name":"Maria RV","date":"Hace 3 meses","rating":5,"photo":None,
   "text":"¡Excelente! Llevo casi 1 año haciéndome la manicura y cada día mejor. Antes no me aguantaban ni dos días y desde que me lo hago aquí… ¡más de 15 días! Me encantan ellas, son maravillosas."},
  {"name":"Marjorie Pachacama","date":"Hace 3 meses","rating":5,"photo":None,
   "text":"Un sitio muy bonito, Andrea una chica muy encantadora y todas las chicas muy majas. Muy recomendable. Un trato muy educado, respetuoso y amigable."},
  {"name":"Estibaliz Tirado Muriel","date":"Hace 4 meses","rating":5,"photo":None,
   "text":"Estoy encantada con el sitio y sobre todo con las chicas. El primer día que fui fue porque recibí una mala noticia y necesitaba despejarme un poco. Llevo poco tiempo yendo pero les he cogido un cariño enorme, son especiales todas ellas. Y con las uñas hacen un trabajo espectacular. Las recomiendo 100%."},
  {"name":"Ana Rivera","date":"Hace 6 meses","rating":5,"photo":None,
   "text":"El trato de las chicas es genial y siempre dejan unas uñas preciosas. ¡Recomendable!"},
  {"name":"noelia vacas","date":"Hace 11 meses","rating":5,"photo":None,
   "text":"Andrea y su equipo son maravillosas y muy buenas profesionales. Utilizan materiales de calidad, se nota en la resistencia de los esmaltes y en la uña. Se adaptan y realizan cualquier diseño de uñas que les pidas."},
]

# ------- Los dos salones, cada uno con su página -------
# Decisión de Pablo (18-12-2026, docs/marketing/seo-webs-salones/03_* del monorepo):
# UNA web con una página por salón. Cada ficha de Google enlaza a la página de SU
# salón (lo pide la política de Business Profile), y Google y las IA dejan de ver
# una web «de Fuenlabrada con Humanes añadido».
#
# Las carpetas («fuenlabrada», «humanes-de-madrid») son las mismas que generará
# «Tu web» del producto: si un día la web se muda allí, las URL no cambian.
#
# `texto_propio`: si el salón tiene texto escrito para sus páginas de servicio.
# Sin él, esas páginas salen con noindex (decisión de Pablo del 18-12: no llenar
# Google de páginas que solo cambian la dirección; es lo que hizo que Google no
# indexara la mitad de Arbolex). Humanes lo tendrá cuando Andrea nos dé lo suyo.
SEDES = {
  "fuen": {
    "carpeta": "fuenlabrada", "localidad": "Fuenlabrada", "slug": SLUG_FUEN,
    "dir": CLIENT["fuen_addr"], "calle": CLIENT["fuen_calle"], "cp": CLIENT["fuen_cp"],
    "tel": CLIENT["tel"], "tel_ver": CLIENT["phone_display"], "wa": CLIENT["whatsapp"],
    "maps": CLIENT["fuen_maps"], "horario": CLIENT["fuen_hours"],
    "mapa_embed": "https://www.google.com/maps?q=Calle%20Escocia%201,%20Fuenlabrada&output=embed",
    "resenas_google": "https://www.google.com/maps/search/Luluca+Nails+Calle+Escocia+1+Fuenlabrada",
    "pill": "Nuestro primer salón · +4 años",
    "presentacion": "Nuestro primer salón, en la calle Escocia: más de cuatro años haciendo uñas en Fuenlabrada. Aquí empezó Luluca y aquí está el equipo con más rodaje.",
    "texto_propio": True,
  },
  "huma": {
    "carpeta": "humanes-de-madrid", "localidad": "Humanes de Madrid", "slug": SLUG_HUMA,
    "dir": CLIENT["huma_addr"], "calle": CLIENT["huma_calle"], "cp": CLIENT["huma_cp"],
    "tel": CLIENT["huma_tel"], "tel_ver": CLIENT["huma_phone_display"],
    "wa": "https://wa.me/34624110886?text=Hola%2C%20quiero%20reservar%20una%20cita%20en%20Luluca%20Nails%20Humanes",
    "maps": CLIENT["huma_maps"], "horario": CLIENT["huma_hours"],
    "mapa_embed": "https://www.google.com/maps?q=Avenida%20Campo%20Hermoso%2044,%20Humanes%20de%20Madrid&output=embed",
    "resenas_google": "https://www.google.com/maps/search/Luluca+Nails+Avenida+Campo+Hermoso+44+Humanes",
    "pill": "Recién abierto",
    "presentacion": "Nuestro segundo salón, abierto en agosto de 2026 en el barrio de Campohermoso. La carta de Luluca de siempre, con agenda propia, acceso a aparcamiento y Andrea al frente.",
    # Texto propio de Humanes (20-12-2026): su carta en Lanzo, el mapa
    # (OpenStreetMap: colegio, estación, a pie), sus reseñas de Google y las
    # respuestas de Andrea del 20-12 (apertura en agosto, bebidas incluidas
    # siempre, acceso a aparcamiento, que se la nombre).
    "sobre": [
      ("Cómo es el salón de Humanes",
       "<p>Lo abrimos en agosto de 2026 en la avenida del Campo Hermoso, y en estos meses ha juntado 20 reseñas en Google, todas de cinco estrellas. Lo que más repiten: el trato cercano, la puntualidad, que todo está limpio y ordenado, y la calidad de los materiales.</p>"
       "<p>Al frente está Andrea. Y algo que hacemos siempre: al llegar te ofrecemos algo de beber, incluido en el servicio.</p>"),
      ("Cómo llegar",
       "<p>Estamos en el barrio de Campohermoso, en la avenida del Campo Hermoso 44, a un paso del colegio Pedro Brimonis y del Ahorramás. Si vienes en coche, el local tiene acceso a aparcamiento. Si vienes en Cercanías, la estación de Humanes (línea C-5) está a unos 12 minutos andando.</p>"
       "<p>Abrimos de lunes a viernes de 10:00 a 20:30 y los sábados de 10:00 a 15:00, así que puedes venir a la salida del trabajo o el sábado por la mañana.</p>"),
      ("Qué puedes hacerte",
       "<p>La carta completa de Luluca: manicura semipermanente, uñas de gel y acrílico, nivelación, pedicura Deluxe Spa, nail art, cejas con hilo, laminado y lifting de pestañas, extensiones de pestañas y gemas dentales. También manicura completa para hombre.</p>"),
    ],
    "faq": [
      ("¿Dónde está Luluca Nails en Humanes?","En la avenida del Campo Hermoso 44 (28970 Humanes de Madrid), en el barrio de Campohermoso, cerca del colegio Pedro Brimonis."),
      ("¿Hay aparcamiento?","Sí, el local tiene acceso a aparcamiento."),
      ("¿Se puede ir en Cercanías?","Sí. La estación de Humanes, final de la línea C-5, está a unos 12 minutos andando del salón."),
      ("¿Qué horario tiene?","De lunes a viernes de 10:00 a 20:30 y los sábados de 10:00 a 15:00."),
      ("¿Hacéis lifting de pestañas?","Sí: lifting de pestañas por 30 € o con tinte por 37 €, y lo puedes reservar online en esta página."),
      ("¿Y si no puedo ir a mi cita?","Puedes anularla desde el enlace de tu recordatorio. Te pedimos que nos avises con al menos 24 horas de antelación."),
    ],
    "texto_propio": False,
  },
}
REVIEWS_SEDE = {"fuen": REVIEWS_FUEN, "huma": REVIEWS_HUMA}

# El widget de reservas de Lanzo. LZ_WIDGET_URL solo para previsualizar en local un
# widget aún sin publicar; lo que se sube a GitHub va siempre con el de producción.
WIDGET_URL = os.environ.get("LZ_WIDGET_URL", "https://app.lanzo.es/embed/widget.js")

def url_sede(k):
    return "/%s/" % SEDES[k]["carpeta"]

def _esc(s):
    return (s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def build_review_cards(reviews=REVIEWS_SEED):
    cards = ""
    for v in reviews:
        name = _esc(v.get("name",""))
        ini = _esc((v.get("name","?").strip()[:1] or "?").upper())
        stars = "★" * max(1, min(5, round(v.get("rating",5))))
        photo = v.get("photo")
        if photo:
            av = f'<div class="av" style="background-image:url(&quot;{_esc(photo)}&quot;);background-size:cover;color:transparent">{ini}</div>'
        else:
            av = f'<div class="av">{ini}</div>'
        cards += (
          '<div class="rev"><div class="top" style="display:flex;align-items:center;gap:12px">'
          + av
          + f'<div><div class="who">{name}</div><div class="stars">{stars}</div></div>'
          + f'<span style="margin-left:auto;width:16px;height:16px;display:inline-flex;flex:0 0 auto">{G_SVG}</span></div>'
          + f'<p>"{_esc(v.get("text",""))}"</p>'
          + f'<div style="color:var(--muted);font-size:12.5px;margin-top:12px">{_esc(v.get("date",""))} · Google</div></div>\n'
        )
    return cards

def write_reviews_json(path="reviews.json"):
    data = {"rating": REVIEWS_RATING, "count": REVIEWS_COUNT,
            "salones": {"fuen": REVIEWS_FUEN, "huma": REVIEWS_HUMA},
            "total": {"rating": REVIEWS_RATING_TOTAL, "count": REVIEWS_COUNT_TOTAL},
            "updated": "2026-12-18", "source": "manual",
            "reviews": REVIEWS_SEED}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def negocios_jsonld():
    """Ficha de cada salon para Google (schema.org NailSalon).

    Es lo que alimenta el panel lateral y el mapa en las busquedas del tipo
    "manicura en Humanes". No llevaba ninguno. Sin `aggregateRating` a
    proposito: la nota puesta por el propio negocio en su web es justo lo que
    Google trata como resena interesada, y las de verdad ya estan en sus fichas.
    """
    return _jsonld_script(negocios_grafo())

def _jsonld_script(grafo):
    return ('<script type="application/ld+json">'
            + json.dumps({"@context":"https://schema.org","@graph":grafo}, ensure_ascii=False)
            + '</script>')

def migas(*pasos):
    """BreadcrumbList. pasos = (nombre, ruta) desde la portada."""
    return {"@type":"BreadcrumbList","itemListElement":[
      {"@type":"ListItem","position":i+1,"name":n,"item":SITE_URL+r} for i,(n,r) in enumerate(pasos)]}

def negocios_grafo(solo=None):
    c=CLIENT
    def salon(k, nombre, tel, maps):
        lat,lon = c[k+"_geo"]
        return {
          "@type":"NailSalon",
          "@id":SITE_URL+"/#"+k,
          "name":"Luluca Nails "+nombre,
          # La página de ESE salón, no la portada: es la que enlaza su ficha de Google.
          "url":SITE_URL+url_sede(k),
          "image":SITE_URL+"/assets/img/hero.jpg",
          "telephone":tel,
          "priceRange":"€€",
          "currenciesAccepted":"EUR",
          "address":{"@type":"PostalAddress","streetAddress":c[k+"_calle"],
                     "addressLocality":nombre,"postalCode":c[k+"_cp"],
                     "addressRegion":"Madrid","addressCountry":"ES"},
          "geo":{"@type":"GeoCoordinates","latitude":lat,"longitude":lon},
          "hasMap":maps,
          "openingHoursSpecification":horario_schema(k),
          "sameAs":[c["instagram"],c["tiktok"],c["facebook"]],
        }
    grafo=[salon("fuen","Fuenlabrada",c["tel"],c["fuen_maps"]),
           salon("huma","Humanes de Madrid",c["huma_tel"],c["huma_maps"])]
    if solo: grafo=[x for x in grafo if x["@id"].endswith("#"+solo)]
    return grafo

def head(title, desc, jsonld="", robots=None, locale="fuen"):
    meta_robots = '<meta name="robots" content="%s">\n' % robots if robots else ""
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{desc}">
{meta_robots}<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<link rel="icon" href="assets/img/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Jost:wght@300;400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/css/styles.css">
{jsonld}
</head>
<body data-locale="{locale}">
<div style="background:var(--forest);color:#fff;text-align:center;font-size:13.5px;padding:9px 16px;line-height:1.35">El mismo Luluca Nails de siempre, ahora también en <b style="color:var(--gold-2)">Humanes de Madrid</b> · Reserva online en Fuenlabrada o Humanes</div>
"""

def header(active):
    def a(href, label, key):
        cls = ' class="active"' if key==active else ''
        return f'<a href="{href}"{cls}>{label}</a>'
    nav = "".join([
        a("index.html","Inicio","inicio"),
        a("servicios.html","Servicios","servicios"),
        a(url_sede("fuen"),"Fuenlabrada","fuen"),
        a(url_sede("huma"),"Humanes","huma"),
        a("galeria.html","Galería","galeria"),
        a("index.html#reservar","Reservar","reservar"),
        a("contacto.html","Contacto","contacto"),
    ])
    return f"""<header class="nav"><div class="hw">
  <a class="brand" href="index.html"><img class="logo-img" src="assets/img/logo-dark.png" alt="Luluca Nails"></a>
  <nav class="menu" id="menu">{nav}</nav>
  <div class="nav-cta">
    <a href="index.html#reservar" class="btn btn-primary">{CAL_ICON} Reservar cita</a>
    <button class="burger" aria-label="Menú" onclick="toggleMenu()"><span></span><span></span><span></span></button>
  </div>
</div></header>
"""

def footer():
    c=CLIENT
    return f"""<footer id="contacto-foot"><div class="fw">
  <div>
    <img class="foot-logo" src="assets/img/logo-light.png" alt="Luluca Nails">
    <p class="about">Centro de uñas, cejas y belleza en Fuenlabrada y Humanes de Madrid. Uñas sanas, 100% veganas y de larga duración, cuidando cada detalle para hacerte brillar.</p>
    <div class="social">
      <a href="{c['instagram']}" target="_blank" rel="noopener" aria-label="Instagram"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1"/></svg></a>
      <a href="{c['tiktok']}" target="_blank" rel="noopener" aria-label="TikTok"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M15 4v9.5a3.5 3.5 0 1 1-3-3.5"/><path d="M15 6a4 4 0 0 0 4 4"/></svg></a>
      <a href="{c['facebook']}" target="_blank" rel="noopener" aria-label="Facebook"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M14 8h2V5h-2a3 3 0 0 0-3 3v2H9v3h2v6h3v-6h2l1-3h-3V8a1 1 0 0 1 1-1z"/></svg></a>
      <a href="{c['whatsapp']}" target="_blank" rel="noopener" aria-label="WhatsApp">{WA_ICON}</a>
    </div>
  </div>
  <div><h5><a href="{url_sede('fuen')}" style="color:inherit">Salón Fuenlabrada</a></h5><a href="{c['fuen_maps']}" target="_blank" rel="noopener">{c['fuen_addr']}</a><a href="tel:{c['tel']}">{c['phone_display']}</a><a href="mailto:{c['email']}">{c['email']}</a><span style="color:#a9b6a9">{c['fuen_hours']}</span></div>
  <div><h5><a href="{url_sede('huma')}" style="color:inherit">Salón Humanes</a></h5><a href="{c['huma_maps']}" target="_blank" rel="noopener">{c['huma_addr']}</a><a href="tel:{c['huma_tel']}">{c['huma_phone_display']}</a><span style="color:#a9b6a9">{c['huma_hours']}</span></div>
  <div><h5>Enlaces</h5><a href="servicios.html">Servicios y precios</a>{"".join('<a href="%s">%s</a>' % (url_guia(g, "fuen"), g["nav"]) for g in GUIAS)}<a href="galeria.html">Galería</a><a href="index.html#reservar">Reservar cita</a><a href="contacto.html">Contacto</a></div>
</div>
<div class="legal">© 2026 Luluca Nails · Fuenlabrada y Humanes · Reservas gestionadas con Lanzo · <a href="aviso-legal.html">Aviso legal</a> · <a href="privacidad.html">Privacidad</a> · <a href="cookies.html">Cookies</a></div>
</footer>
"""

def tira_guias(actual="", sede=None):
    """Enlaces a las páginas de servicio. Una pagina nueva sin enlaces desde el
    resto del sitio es una pagina que Google tarda en encontrar y que nadie
    pincha; estas cuelgan de la home, de la carta, de cada salón y del pie.
    Con `sede`, solo las de ese salón; sin ella, las de los dos."""
    def linea(k):
        return " · ".join(
          ('<b>%s</b>' % g["nav"]) if g["id"] == actual
          else ('<a href="%s">%s</a>' % (url_guia(g, k), g["nav"]))
          for g in GUIAS)
    if sede:
        return '<p class="tira-guias">En %s: %s</p>' % (SEDES[sede]["localidad"], linea(sede))
    return ''.join('<p class="tira-guias">En <a href="%s">%s</a>: %s</p>'
                   % (url_sede(k), SEDES[k]["localidad"], linea(k)) for k in SEDES)

def widget_reserva(sede=None):
    """La reserva. UNA PÁGINA POR SALÓN TAMBIÉN AQUÍ (Pablo, 20-12-2026): en la página
    de un salón, solo el widget de Lanzo de ese salón, sin selector; quien quiera el
    otro tiene un enlace a SU página. En la portada no hay widget: dos tarjetas que
    llevan a la reserva de cada salón. Así cada página habla de un solo sitio, que es
    lo que hace que Google y la clienta no se confundan."""
    if not sede:
        tarjetas = "".join(
          '<a class="lz-sal" href="%s#reservar"><span class="lz-sal-n">Reservar en %s</span><span class="lz-sal-d">%s</span></a>'
          % (url_sede(k), s["localidad"], s["dir"]) for k, s in SEDES.items())
        return ('<div class="lz-book"><div class="lz-paso">¿En qué salón quieres tu cita?</div>'
                f'<div class="lz-salones lz-salones-col">{tarjetas}</div>'
                '<div class="lz-pick">Cada salón tiene su propia agenda y su propio equipo: la cita se guarda solo en el que elijas.</div></div>')
    otra = [o for o in SEDES if o != sede][0]
    return (f'<div id="lz-book" class="lz-book" data-widget="{WIDGET_URL}" data-salon="{SEDES[sede]["slug"]}">'
            '<div id="lz-w" class="lz-w"></div>'
            f'<p class="lz-otro">¿Te pilla mejor <a href="{url_sede(otra)}#reservar">{SEDES[otra]["localidad"]}</a>? Reserva en su página: cada salón tiene su agenda.</p></div>')

def mobilebar(sede=None):
    """Barra fija del móvil. En las páginas de un salón, su WhatsApp y su agenda
    (la de la misma página), no los de Fuenlabrada en la portada."""
    wa = SEDES[sede]["wa"] if sede else CLIENT['whatsapp']
    reservar = "#reservar" if sede else "index.html#reservar"
    return f"""<div class="mobile-book">
  <a href="{wa}" target="_blank" rel="noopener" class="btn btn-wa call" aria-label="WhatsApp">{WA_ICON}</a>
  <a href="{reservar}" class="btn btn-primary">Reservar cita</a>
</div>
"""

def scripts():
    return """<div class="lb" id="lb" onclick="closeLb(event)"><button class="lb-close" onclick="closeLb(event)">&times;</button><img id="lb-img" src="" alt=""></div>
<script>
var NAMES={fuen:'Fuenlabrada',huma:'Humanes'};
function setLocale(k){document.body.dataset.locale=k;document.querySelectorAll('[data-locname]').forEach(function(e){e.textContent=NAMES[k];});document.querySelectorAll('.seg-btn').forEach(function(b){b.classList.toggle('on',b.dataset.k===k);});}
function lzSwitchLoc(btn){document.querySelectorAll('.lz-locbtn').forEach(function(b){b.classList.toggle('on',b===btn);});if(btn.dataset.k)setLocale(btn.dataset.k);if(window.__lzSwitch)window.__lzSwitch(btn.dataset.slug,btn.dataset.wa||'#');}
function lzGoto(k){var b=document.querySelector('.lz-locbtn[data-k="'+k+'"]');if(b)lzSwitchLoc(b);}
function toggleMenu(){document.getElementById('menu').classList.toggle('open');}
function openCat(id){var d=document.getElementById(id);if(d){d.open=true;d.scrollIntoView({behavior:'smooth',block:'start'});}}
function openLb(src){var lb=document.getElementById('lb');document.getElementById('lb-img').src=src;lb.classList.add('on');}
function closeLb(e){document.getElementById('lb').classList.remove('on');}
// ---- Reseñas de Google: refresco automático desde reviews.json ----
(function(){
  var grid=document.getElementById('rev-grid'); if(!grid) return;
  var G='<svg viewBox="0 0 48 48" width="16" height="16"><path fill="#4285F4" d="M45.12 24.5c0-1.56-.14-3.06-.4-4.5H24v8.51h11.84c-.51 2.75-2.06 5.08-4.39 6.64v5.52h7.11c4.16-3.83 6.56-9.47 6.56-16.17z"/><path fill="#34A853" d="M24 46c5.94 0 10.92-1.97 14.56-5.33l-7.11-5.52c-1.97 1.32-4.49 2.1-7.45 2.1-5.73 0-10.58-3.87-12.31-9.07H4.34v5.7C7.96 41.07 15.4 46 24 46z"/><path fill="#FBBC05" d="M11.69 28.18C11.25 26.86 11 25.45 11 24s.25-2.86.69-4.18v-5.7H4.34C2.85 17.09 2 20.45 2 24s.85 6.91 2.34 9.88l7.35-5.7z"/><path fill="#EA4335" d="M24 10.75c3.23 0 6.13 1.11 8.41 3.29l6.31-6.31C34.91 4.18 29.93 2 24 2 15.4 2 7.96 6.93 4.34 14.12l7.35 5.7c1.73-5.2 6.58-9.07 12.31-9.07z"/></svg>';
  function esc(s){return (''+(s||'')).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
  function stars(n){n=Math.max(1,Math.min(5,Math.round(n||5)));var s='';for(var i=0;i<n;i++)s+='★';return s;}
  fetch('/reviews.json',{cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(d){
    if(!d||!d.reviews||!d.reviews.length) return;
    // Las cifras viven marcadas por sitio (total, fuen, huma) y se refrescan todas
    // de una pasada: estan repetidas en el heroe, en la franja y en las fichas, y
    // antes solo se actualizaban las dos de esta seccion.
    var agg={total:d.total||{rating:d.rating,count:d.count},
             fuen:(d.salones&&d.salones.fuen)||{rating:d.rating,count:d.count},
             huma:(d.salones&&d.salones.huma)||null};
    document.querySelectorAll('[data-rev-score]').forEach(function(e){
      var a=agg[e.getAttribute('data-rev-score')]; if(a&&a.rating) e.textContent=(''+a.rating).replace('.',',');
    });
    document.querySelectorAll('[data-rev-count]').forEach(function(e){
      var a=agg[e.getAttribute('data-rev-count')]; if(a&&(a.count||a.count===0)) e.textContent=a.count;
    });
    grid.innerHTML=d.reviews.map(function(v){
      var ini=esc(((v.name||'?').trim().charAt(0)||'?').toUpperCase());
      var av = v.photo ? '<div class="av" style="background-image:url('+JSON.stringify(v.photo)+');background-size:cover;color:transparent">'+ini+'</div>' : '<div class="av">'+ini+'</div>';
      return '<div class="rev"><div class="top" style="display:flex;align-items:center;gap:12px">'+av+'<div><div class="who">'+esc(v.name)+'</div><div class="stars">'+stars(v.rating)+'</div></div><span style="margin-left:auto;width:16px;height:16px;display:inline-flex;flex:0 0 auto">'+G+'</span></div><p>"'+esc(v.text)+'"</p><div style="color:var(--muted);font-size:12.5px;margin-top:12px">'+esc(v.date)+' · Google</div></div>';
    }).join('');
  }).catch(function(){});
})();
// ===== Reservas: el widget de Lanzo del salón de esta página =====
// Decisión de Pablo (20-12-2026): la reserva es la de Lanzo (app.lanzo.es/embed/widget.js)
// y no un widget propio, así le llega a Luluca cada mejora del producto sin tocar este
// repositorio (varios servicios, política de cancelación, «Tu cita», «solo por
// WhatsApp», garantía...). El widget propio (v1-v3) está en el historial de git.
// Uno por página y sin selector: cada página es de UN salón (ver widget_reserva).
(function(){
  var root=document.getElementById('lz-book'); if(!root||!root.dataset.salon) return;
  var sc=document.createElement('script');
  sc.src=root.dataset.widget; sc.dataset.salon=root.dataset.salon; sc.dataset.target='#lz-w';
  document.body.appendChild(sc);
})();
</script>
</body>
</html>
"""

# ---------- INDEX ----------
def build_index():
    c=CLIENT
    cats=[
      ("Manicura","Semipermanente, tradicional, sin esmaltar y kids.","assets/img/cat-manicura.jpg"),
      ("Pedicura","Deluxe Spa, semipermanente y tradicional.","https://images.unsplash.com/photo-1519415510236-718bdfcd89c8?w=600&h=420&q=80&auto=format&fit=crop"),
      ("Uñas esculpidas","Gel y acrílico: uñas nuevas y rellenos.","assets/img/cat-esculpidas.jpg"),
      ("Nail art y diseños","Francesa, ojo de gato, baby boomer y decoraciones.","assets/img/cat-nailart.jpg"),
      ("Pestañas y cejas","Lifting de pestañas, tinte y laminado de cejas.","https://images.unsplash.com/photo-1589710751893-f9a6770ad71b?w=600&h=420&q=80&auto=format&fit=crop"),
      ("Depilación con hilo","Cejas, labio, mentón, patillas y cara completa.","https://images.unsplash.com/photo-1618322802324-a9185814211d?w=600&h=420&q=80&auto=format&fit=crop"),
      ("Gemas dentales","Un toque de brillo a tu sonrisa. También Swarovski.","assets/img/cat-gemas.jpg"),
    ]
    cat_html=""
    for i,(t,d,img) in enumerate(cats):
        more = "Pregunta por celebraciones →" if False else "Ver servicios →"
        cat_html+=f'<a class="cat" href="servicios.html"><div class="thumb thumb-fallback"><img src="{img}" alt="{t}" loading="lazy" onerror="this.style.display=\'none\'"></div><div class="c-body"><h3>{t}</h3><p>{d}</p><span class="more">{more}</span></div></a>\n'
    cat_html+='<a class="cat" href="#party"><div class="thumb thumb-fallback" style="display:flex;align-items:center;justify-content:center;background:var(--forest)"><span style="font-family:\'Cormorant Garamond\',serif;color:var(--gold-2);font-size:30px">Beauty Party</span></div><div class="c-body"><h3>Beauty Party</h3><p>Cumpleaños y celebraciones de belleza para grupos.</p><span class="more">Pregunta por celebraciones →</span></div></a>\n'

    gal="".join([f'<div class="gal" onclick="openLb(\'assets/img/work/work-{i}.jpg\')"><img src="assets/img/work/work-{i}.jpg" alt="Trabajo de Luluca Nails" loading="lazy"></div>' for i in range(1,9)])

    days=""
    off={28,29,30,31,2,3,10,17,24,31}
    # simple month grid Aug 2026 starting positions like before
    grid=[('off','28'),('off','29'),('off','30'),('off','31'),('free','1'),('off','2'),('off','3'),
          ('free','4'),('free','5'),('free','6'),('free','7'),('free','8'),('free','9'),('off','10'),
          ('free','11'),('sel','12'),('free','13'),('free','14'),('free','15'),('free','16'),('off','17'),
          ('free','18'),('free','19'),('free','20'),('free','21'),('free','22'),('free','23'),('off','24'),
          ('free','25'),('free','26'),('free','27'),('free','28'),('free','29'),('free','30'),('off','31')]
    days="".join([f'<div class="day {k}">{v}</div>' for k,v in grid])

    rev_cards_html = build_review_cards()

    body=f"""{header('inicio')}
<section class="hero"><div class="wrap">
  <div class="hero-copy">
    <span class="eyebrow">Salón de uñas, cejas y belleza · <span data-locname>Fuenlabrada</span></span>
    <h1>Uñas <em>sanas</em>,<br>cuidadas al detalle.</h1>
    <p class="lead">Manicura semipermanente, uñas de gel y acrílico, nail art, cejas y pestañas en <b>Fuenlabrada</b> y <b>Humanes de Madrid</b>. Técnicas profesionales, trato cercano y tu cita reservada en un minuto.</p>
    <div class="hero-actions">
      <a href="index.html#reservar" class="btn btn-gold">{CAL_ICON} Reservar cita</a>
      <a href="servicios.html" class="btn btn-ghost">Ver servicios</a>
    </div>
    <div class="hero-trust"><span class="stars">★★★★★</span><span><b style="color:var(--forest)">Excelente</b> · <span data-rev-score="total">{_num(REVIEWS_RATING_TOTAL)}</span> · <span data-rev-count="total">{REVIEWS_COUNT_TOTAL}</span> reseñas en Google</span></div>
  </div>
  <div class="hero-photo thumb-fallback"><img src="assets/img/hero.jpg" alt="Uñas y manicura en Luluca Nails Fuenlabrada"><div class="badge"><div class="n">+4</div><small>años cuidando<br>tus uñas en Fuenlabrada</small></div></div>
</div></section>

<section style="background:#edf0ea;border-top:1px solid rgba(0,0,0,.05);border-bottom:1px solid rgba(0,0,0,.05)"><div class="wrap" style="display:flex;flex-wrap:wrap;gap:12px 26px;justify-content:center;align-items:center;padding:18px 20px;font-size:14px;color:var(--forest)">
  <span><b>100% veganas</b></span><span style="opacity:.3">·</span>
  <span><b>Sin productos testados en animales</b></span><span style="opacity:.3">·</span>
  <span><b>Esmaltes de larga duración</b></span><span style="opacity:.3">·</span>
  <span><b><span data-rev-score="total">{_num(REVIEWS_RATING_TOTAL)}</span>★</b> · <span data-rev-count="total">{REVIEWS_COUNT_TOTAL}</span> reseñas en Google</span><span style="opacity:.3">·</span>
  <span><b>Dos centros</b> en Madrid: <b>+4 años</b> en Fuenlabrada y recién abiertas en Humanes</span>
</div></section>

<section class="booking sec-pad" id="reservar" style="background:#eef1ec"><div class="wrap" style="align-items:start">
  <div class="booking-head" style="grid-column:1/-1;text-align:center;max-width:660px;margin:0 auto 6px">
    <span class="eyebrow">Reserva online</span>
    <h2 style="font-size:clamp(32px,4.6vw,48px);color:var(--forest);margin:12px 0 10px">Reserva online, sin llamadas</h2>
    <p style="color:var(--muted)">Elige tu servicio y el calendario te muestra al momento los días con hueco. Sin llamadas ni esperas.</p>
  </div>
  <div class="booking-copy">
    <h3 style="font-family:'Cormorant Garamond',serif;font-size:27px;color:var(--forest);margin-bottom:14px">En 3 pasos, cita confirmada</h3>
    <ul>
      <li><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6 9 17l-5-5"/></svg> Disponibilidad en tiempo real</li>
      <li><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6 9 17l-5-5"/></svg> Recordatorio automático de tu cita</li>
      <li><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6 9 17l-5-5"/></svg> Cambios y cancelaciones fáciles</li>
    </ul>
    <a href="{c['whatsapp']}" target="_blank" rel="noopener" class="btn btn-wa">{WA_ICON} ¿Prefieres WhatsApp? Escríbenos</a>
  </div>
  {widget_reserva()}
</div></section>


<section class="cats sec-pad" id="servicios"><div class="wrap">
  <div class="head"><span class="eyebrow">Nuestros servicios</span><h2>Todo para tus manos, tu mirada y tu piel</h2><p>Siete familias de servicios. Toca la que te interese para ver todos los detalles y precios.</p></div>
  <div class="cat-grid">{cat_html}</div>
  {tira_guias()}
</div></section>
<section class="gallery sec-pad" id="galeria"><div class="wrap">
  <div class="head"><div><span class="eyebrow">Nuestro trabajo</span><h2>Nail art hecho a tu medida</h2><p>Diseños reales de Luluca. Aquí es donde ponemos el color.</p></div><a href="galeria.html" class="btn btn-ghost">Ver galería completa</a></div>
  <div class="gal-grid">{gal}</div>
</div></section>

<section class="pillars sec-pad" id="nosotros"><div class="wrap">
  <div class="head"><span class="eyebrow">Por qué Luluca</span><h2>Belleza, sí. Pero primero, salud.</h2><p>Cada clienta disfruta de un momento para sí misma y sale con unas uñas cuidadas, elegantes y sanas.</p></div>
  <div class="pil-grid">
    <div class="pil"><div class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10z"/></svg></div><h3>Uñas sanas</h3><p>Priorizamos la salud de tu uña natural en cada técnica y cada retirada.</p></div>
    <div class="pil"><div class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M12 3l2.2 4.5L19 8l-3.5 3.4L16.3 16 12 13.7 7.7 16l.8-4.6L5 8l4.8-.5z"/></svg></div><h3>Veganas y cruelty-free</h3><p>Productos 100% veganos y sin testar en animales, de calidad profesional y larga duración.</p></div>
    <div class="pil"><div class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M17 21v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2"/><circle cx="10" cy="8" r="3.2"/><path d="M21 21v-2a4 4 0 0 0-3-3.8"/></svg></div><h3>Trato cercano</h3><p>Un espacio pensado para ti, con asesoramiento personalizado.</p></div>
  </div>
</div></section>


<section class="party sec-pad" id="party">
  <div class="bg thumb-fallback"><img src="https://images.unsplash.com/photo-1638417568431-d518a9b7c11e?w=1400&h=650&q=80&auto=format&fit=crop" alt="" onerror="this.style.display='none'"></div>
  <div class="ov"></div>
  <div class="wrap"><div class="txt"><span class="eyebrow">Celebraciones</span><h2>Beauty Party: celebra diferente</h2><p>Cumpleaños y fiestas de belleza para grupos, con uñas, cejas y pestañas en un ambiente exclusivo. Cuéntanos tu idea y la preparamos.</p></div><a href="{c['whatsapp']}" target="_blank" rel="noopener" class="btn btn-gold">Pregunta por celebraciones</a></div>
</section>

<section class="reviews sec-pad" id="opiniones"><div class="wrap">
  <div class="head"><span class="eyebrow">Opiniones</span><h2>Lo que dicen nuestras clientas</h2></div>
  <div class="rev-summary" style="display:flex;align-items:center;justify-content:center;gap:16px;margin:0 auto 36px;max-width:540px">
    <div id="rev-score" data-rev-score="total" style="font-family:'Cormorant Garamond',serif;font-size:54px;line-height:1;color:var(--forest);font-weight:600">{_num(REVIEWS_RATING_TOTAL)}</div>
    <div>
      <div class="stars" style="font-size:22px;letter-spacing:2px">★★★★★</div>
      <div style="color:var(--muted);font-size:14px;margin-top:5px;display:flex;align-items:center;gap:7px"><span style="width:16px;height:16px;display:inline-flex;flex:0 0 auto"><svg viewBox="0 0 48 48" width="16" height="16"><path fill="#4285F4" d="M45.12 24.5c0-1.56-.14-3.06-.4-4.5H24v8.51h11.84c-.51 2.75-2.06 5.08-4.39 6.64v5.52h7.11c4.16-3.83 6.56-9.47 6.56-16.17z"/><path fill="#34A853" d="M24 46c5.94 0 10.92-1.97 14.56-5.33l-7.11-5.52c-1.97 1.32-4.49 2.1-7.45 2.1-5.73 0-10.58-3.87-12.31-9.07H4.34v5.7C7.96 41.07 15.4 46 24 46z"/><path fill="#FBBC05" d="M11.69 28.18C11.25 26.86 11 25.45 11 24s.25-2.86.69-4.18v-5.7H4.34C2.85 17.09 2 20.45 2 24s.85 6.91 2.34 9.88l7.35-5.7z"/><path fill="#EA4335" d="M24 10.75c3.23 0 6.13 1.11 8.41 3.29l6.31-6.31C34.91 4.18 29.93 2 24 2 15.4 2 7.96 6.93 4.34 14.12l7.35 5.7c1.73-5.2 6.58-9.07 12.31-9.07z"/></svg></span> <span id="rev-count-num" data-rev-count="total">{REVIEWS_COUNT_TOTAL}</span> reseñas reales en Google, entre los dos salones</div>
    </div>
  </div>
  <p class="center" style="color:var(--muted);font-size:14px;margin:-22px 0 32px">Fuenlabrada <b style="color:var(--forest)"><span data-rev-score="fuen">{_num(REVIEWS_FUEN['rating'])}</span>★</b> (<span data-rev-count="fuen">{REVIEWS_FUEN['count']}</span> reseñas) · Humanes <b style="color:var(--forest)"><span data-rev-score="huma">{_num(REVIEWS_HUMA['rating'])}</span>★</b> (<span data-rev-count="huma">{REVIEWS_HUMA['count']}</span> reseñas)</p>
  <div class="rev-grid" id="rev-grid">{rev_cards_html}</div>
  <p class="center" style="margin-top:28px"><a href="https://www.google.com/maps/search/Luluca+Nails+Fuenlabrada" target="_blank" rel="noopener" class="btn btn-ghost">Ver todas las reseñas en Google</a></p>
</div></section>

<section class="locs sec-pad" id="locales"><div class="wrap">
  <div class="head"><span class="eyebrow">Dónde estamos</span><h2>Nuestros dos salones</h2></div>
  <p class="subnote">Luluca Nails en Fuenlabrada y en Humanes de Madrid. Cada salón tiene su equipo y su propia agenda: elige el que te pille mejor.</p>
  <div class="loc-grid">
    <div class="loc"><div class="map"><iframe loading="lazy" src="https://www.google.com/maps?q=Calle%20Escocia%201,%20Fuenlabrada&output=embed"></iframe></div><div class="body"><span class="tag-here">Fuenlabrada</span><span class="tag-pill">Nuestro primer salón · 4 años</span><h3><a href="{url_sede('fuen')}" style="color:inherit;text-decoration:none">Fuenlabrada</a></h3><div class="info"><div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg> {c['fuen_addr']}</div><div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3-8.6A2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.2a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg> {c['phone_display']}</div><div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg> {c['fuen_hours']}</div><div><svg viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M12 3l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.5 9.2l5.9-.9z"/></svg> <span data-rev-score="fuen">{_num(REVIEWS_FUEN['rating'])}</span> en Google · <span data-rev-count="fuen">{REVIEWS_FUEN['count']}</span> reseñas</div></div><div class="actions"><a href="{url_sede('fuen')}#reservar" class="btn btn-primary">Reservar en Fuenlabrada</a><a href="{c['whatsapp']}" target="_blank" rel="noopener" class="btn btn-wa">{WA_ICON} WhatsApp</a><a href="{c['fuen_maps']}" target="_blank" rel="noopener" class="btn btn-ghost">Cómo llegar</a><a href="{url_sede('fuen')}" class="btn btn-ghost">Ver el salón</a></div></div></div>
    <div class="loc"><div class="map"><iframe loading="lazy" src="https://www.google.com/maps?q=Avenida%20Campo%20Hermoso%2044,%20Humanes%20de%20Madrid&output=embed"></iframe></div><div class="body"><span class="tag-here">Humanes</span><span class="tag-pill nuevo">Recién abierto</span><h3><a href="{url_sede('huma')}" style="color:inherit;text-decoration:none">Humanes de Madrid</a></h3><div class="info"><div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg> {c['huma_addr']}</div><div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3-8.6A2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.2a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg> {c['huma_phone_display']}</div><div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg> {c['huma_hours']}</div><div><svg viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M12 3l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.5 9.2l5.9-.9z"/></svg> <span data-rev-score="huma">{_num(REVIEWS_HUMA['rating'])}</span> en Google · <span data-rev-count="huma">{REVIEWS_HUMA['count']}</span> reseñas</div></div><div class="actions"><a href="{url_sede('huma')}#reservar" class="btn btn-primary">Reservar en Humanes</a><a href="{c['huma_whatsapp']}" target="_blank" rel="noopener" class="btn btn-wa">{WA_ICON} WhatsApp</a><a href="{c['huma_maps']}" target="_blank" rel="noopener" class="btn btn-ghost">Cómo llegar</a><a href="{url_sede('huma')}" class="btn btn-ghost">Ver el salón</a></div></div></div>
  </div>
</div></section>
{footer()}{mobilebar()}{scripts()}"""
    return head("Uñas y manicura en Fuenlabrada y Humanes | Luluca Nails",
                "Salón de uñas, cejas y pestañas en Fuenlabrada y Humanes de Madrid. Manicura semipermanente, uñas de gel y acrílico, nivelación, pedicura y nail art. 100% veganas. Reserva tu cita online.",
                negocios_jsonld()) + body

# ---------- SERVICIOS ----------
def build_servicios():
    # La carta vive aparte, en fuente/catalogo-servicios.html: es el unico trozo de
    # la web que no se genera desde datos, sino que se escribe a mano cuando el salon
    # cambia precios. Antes la fuente era un luluca_servicios.html que no estaba en el
    # repositorio, asi que build.py no se podia ejecutar entero; se reconstruyo el
    # 8-10-2026 desde el servicios.html publicado y ya viaja con el codigo.
    catalog=open(os.path.join(OUT,"fuente","catalogo-servicios.html"),encoding="utf-8").read().strip()
    catalog=catalog.replace('class="cat"','class="cat2"')
    c=CLIENT
    body=f"""{header('servicios')}
<section class="page-hero"><span class="eyebrow">Carta de servicios</span><h1>Nuestros servicios y precios</h1><p>Todo lo que hacemos, ordenado por categorías para que encuentres el tuyo en segundos. Toca una categoría para desplegarla.</p>{tira_guias()}</section>
<div class="chips"><div class="cw">
  <span class="chip" onclick="openCat('manicura')">Manicura</span>
  <span class="chip" onclick="openCat('pedicura')">Pedicura</span>
  <span class="chip" onclick="openCat('esculpidas')">Uñas esculpidas</span>
  <span class="chip" onclick="openCat('nailart')">Nail art</span>
  <span class="chip" onclick="openCat('mirada')">Pestañas y cejas</span>
  <span class="chip" onclick="openCat('depilacion')">Depilación con hilo</span>
  <span class="chip" onclick="openCat('gemas')">Gemas dentales</span>
</div></div>
{catalog}
<section class="reserva-band" id="reserva"><span class="eyebrow" style="color:var(--gold-2)">Reserva online</span><h2>¿Lo tienes claro? Reserva en un minuto</h2><p>Elige día y hora en la agenda del salón que prefieras: Fuenlabrada o Humanes de Madrid. Sin llamadas ni esperas.</p><a href="index.html#reservar" class="btn btn-gold">Ir a reservar</a></section>
<div class="disc">Precios y servicios orientativos según la lista del salón. Las duraciones son aproximadas y pueden variar según el estado de la uña. Consulta cualquier duda antes de tu cita.</div>
{footer()}{mobilebar()}{scripts()}"""
    return head("Precios de manicura y uñas en Fuenlabrada | Luluca Nails","Carta completa con los precios de Luluca Nails en Fuenlabrada y Humanes: manicura semipermanente, uñas de gel y acrílico, nivelación, pedicura, nail art, pestañas, cejas y gemas dentales.")+body

# ---------- GUÍAS DE SERVICIO (páginas de aterrizaje) ----------
# Una página por servicio estrella: es lo que se busca en Google ("manicura
# semipermanente en Fuenlabrada") y lo que la home no puede responder sin
# convertirse en un ladrillo. Los precios y las duraciones salen de la carta
# real del salón; si cambian ahí, hay que cambiarlos aquí.
#
# PENDIENTE DE REPASO DE ANDREA: los textos los redacta el generador, no ella.
# Todo lo que afirman está en su carta o es práctica corriente del oficio, pero
# hablan en su nombre y conviene que los lea antes de darlos por buenos.
GUIAS = [
  {
    "slug":"manicura-semipermanente.html", "id":"manicura-semipermanente",
    # Tres servicios que hacen los dos salones pero que solo están en la carta
    # online de Humanes (20-12-2026): en Fuenlabrada se piden por WhatsApp.
    "precios_sede":{
      "huma":[("Retirar semi + manicura básica con cutículas","· 30 min","12,90 €"),
              ("Manicura completa hombres","· 60 min","20,90 €")],
      "fuen":[("Manicura completa hombres","Pídelo por WhatsApp · 60 min","20,90 €")],
    },
    "nav":"Manicura semipermanente",
    "title":"Manicura semipermanente en Fuenlabrada y Humanes | Luluca Nails",
    "desc":"Manicura semipermanente desde 14,90 € en Luluca Nails, Fuenlabrada y Humanes de Madrid. Esmaltes 100% veganos de larga duración. Reserva tu cita online en un minuto.",
    "eyebrow":"Manicura semipermanente",
    "h1":"Manicura semipermanente en Fuenlabrada y Humanes",
    "intro":"El esmaltado que no se salta el día dos. Lo hacemos cuidando la uña natural: sin limar de más, sin prisas y con esmaltes 100% veganos de larga duración.",
    "desde":"14,90 €", "dura":"40 min", "aguanta":"2 a 3 semanas",
    "cuerpo":[
      ("Qué es exactamente",
       "<p>El semipermanente es un esmalte que se cura con lámpara y se queda fijo: ni se raya al hacer la compra ni se levanta al abrir una lata. Nada que ver con el esmalte tradicional, que necesita su rato de secado y aguanta con suerte tres o cuatro días.</p>"
       "<p>No lleva extensión y no alarga la uña: viste <b>tu</b> uña. Si lo que quieres es largo, lo tuyo son las <a href=\"unas-de-gel-y-acrilico.html\">uñas de gel o acrílico</a>; y si la tienes fina o te gustaría verla más recta, mira la <a href=\"nivelacion.html\">nivelación</a>.</p>"),
      ("Cómo lo hacemos",
       "<p>Retiramos el semipermanente anterior sin arrancar nada, limamos la forma que quieras, empujamos la cutícula y esmaltamos. La cita base son 40 minutos y sales con las manos secas y listas.</p>"
       "<p>Lo que no hacemos: acelerar la retirada tirando del esmalte. Es la forma más rápida de dejar la uña fina y quebradiza, y de que la siguiente te dure menos. Preferimos tardar cinco minutos más.</p>"),
      ("Cuánto aguanta",
       "<p>Entre dos y tres semanas, según lo que te crezca la uña y lo que trabajes con las manos. Cuando empieza a verse la raíz es el momento de volver: no hace falta esperar a que se levante.</p>"
       "<p>Si se te rompe una uña entre citas, la reparamos por 1,50 €. No hay que rehacer la mano entera.</p>"),
    ],
    "precios":[
      ("Esmaltado semipermanente color liso","Retirar semi, limar, empujar cutículas y esmaltar · 40 min","14,90 €"),
      ("Esmaltado semi con cutículas","Con retirada de cutículas · 45 min","19,90 €"),
      ("Esmaltado semi con francesa básica","· 45 min","17,90 €"),
      ("Manicura completa semi","Con exfoliación, hidratación con vela especial y masaje · 60 min","26,90 €"),
      ("Retirar semi + manicura básica","Cuando quieres darle un respiro al color","8 €"),
      ("Reparar 1 uña en semi","","1,50 €"),
    ],
    "faq":[
      ("¿Estropea la uña natural?","No, si se retira bien. Lo que estropea la uña es arrancar el esmalte o limar de más al quitarlo. Nosotras retiramos con producto y paciencia: la salud de tu uña va primero en cada cita."),
      ("¿Tengo que venir con las uñas limpias?","No hace falta. La retirada del semipermanente anterior va incluida en el precio del esmaltado."),
      ("¿Cuánto dura la cita?","40 minutos el esmaltado color liso. Con retirada de cutículas, francesa o la manicura completa con masaje, cuenta entre 45 y 60 minutos."),
      ("¿Los esmaltes son veganos?","Sí. Trabajamos solo con esmaltes 100% veganos y sin testar en animales, de calidad profesional y larga duración."),
      ("¿Puedo reservar sin llamar?","Sí. Eliges servicio y hora en la agenda de esta página y la cita queda confirmada al momento, con recordatorio automático."),
    ],
  },
  {
    "slug":"unas-de-gel-y-acrilico.html", "id":"unas-de-gel-y-acrilico",
    "precios_sede":{
      "huma":[("Retirar acrílico + manicura básica","Para volver a tu uña natural · 60 min","18,90 €")],
      "fuen":[("Retirar acrílico + manicura básica","Pídelo por WhatsApp · 60 min","18,90 €")],
    },
    "nav":"Uñas de gel y acrílico",
    "title":"Uñas de gel y acrílico en Fuenlabrada y Humanes | Luluca Nails",
    "desc":"Uñas esculpidas de gel y acrílico desde 31,90 € en Luluca Nails, Fuenlabrada y Humanes de Madrid. Uñas nuevas, rellenos, baby boomer y reconstrucción de uñas mordidas.",
    "eyebrow":"Uñas esculpidas",
    "h1":"Uñas de gel y acrílico en Fuenlabrada y Humanes",
    "intro":"Largo, forma y resistencia a tu medida. Esculpimos la uña desde cero —gel, soft gel o acrílico— y la mantenemos con rellenos cada tres semanas.",
    "desde":"31,90 €", "dura":"65 min", "aguanta":"3 semanas entre rellenos",
    "cuerpo":[
      ("Gel, soft gel o acrílico: cuál te toca",
       "<p>Los tres sirven para alargar y reforzar, y la elección depende de tu uña y de lo que hagas con las manos, no de cuál esté de moda. El <b>soft gel</b> es el más ligero y el de acabado más natural. El <b>acrílico</b> aguanta más castigo y es el que mejor funciona en uñas muy mordidas o muy planas. Te lo decimos en la cita, con tu mano delante.</p>"
       "<p>Si lo que buscas es solo color sobre tu uña, sin alargar, lo tuyo es la <a href=\"manicura-semipermanente.html\">manicura semipermanente</a>.</p>"),
      ("Uñas nuevas y rellenos",
       "<p>La primera cita es la larga: entre 65 y 80 minutos según el largo y la forma. A partir de ahí solo necesitas el <b>relleno</b>, 60 minutos cada tres semanas, que cubre la raíz que ha crecido y renueva el color.</p>"
       "<p>El relleno tiene precio de relleno mientras no haya uñas rotas y no hayan pasado más de tres semanas. Pasado eso la mano se rehace, y el precio es el de uñas nuevas.</p>"),
      ("Uñas mordidas",
       "<p>Es de lo que más hacemos, y aquí no hay que dar explicaciones al llegar. La reconstrucción da forma y largo a una uña que casi no tiene lecho, y de paso quita las ganas de seguir mordiendo, porque ya hay algo bonito que cuidar.</p>"),
    ],
    "precios":[
      ("Uñas nuevas con extensión + semi / tradicional","Máximo de largo molde nº2, color liso · 75 min","36,90 €"),
      ("Uñas nuevas con extensión · Soft Gel","Alargamiento con soft gel · 70 min","31,90 €"),
      ("Uñas nuevas sin extensión + semi / tradicional","· 65 min","31,90 €"),
      ("Uñas nuevas Stiletto · Bailarina · XXL","Largo superior a molde nº2 · 80 min","40,90 €"),
      ("Uñas nuevas con extensión baby boomer","· 80 min","45,90 €"),
      ("Reconstrucción de uñas mordidas","· 75 min","40,90 €"),
      ("Rellenos + semi / tradicional","Sin uñas rotas, hasta 3 semanas · 60 min","31,90 €"),
      ("Retirar gel / acrílico","Retirar, limar, empujar cutícula y brillo tratamiento","13 €"),
    ],
    "faq":[
      ("¿Cada cuánto hay que rellenar?","Cada tres semanas. Es el margen en el que el relleno sigue siendo un relleno: más allá, la uña ha crecido tanto que hay que rehacerla."),
      ("¿Puedo quitármelas cuando quiera?","Sí, y conviene hacerlo en el salón: retirar gel o acrílico en casa a tirones se lleva por delante capas de tu uña. La retirada cuesta 13 € e incluye limado y brillo de tratamiento."),
      ("¿Se pueden poner en uñas muy cortas o mordidas?","Sí. La reconstrucción de uñas mordidas está pensada justo para eso."),
      ("¿Cuánto se tarda la primera vez?","Entre 65 y 80 minutos, según el largo y la forma que elijas."),
      ("¿Y si se me rompe una?","La reparamos: 4,50 € la uña rota y 2,50 € el parche. No hay que rehacer la mano."),
    ],
  },
  {
    "slug":"nivelacion.html", "id":"nivelacion-de-unas", "nombre":"Nivelación de uñas",
    "nav":"Nivelación",
    "title":"Nivelación de uñas en Fuenlabrada y Humanes | Luluca Nails",
    "desc":"Nivelación de uñas con base rubber por 27 € en Luluca Nails, Fuenlabrada y Humanes de Madrid. Para uñas finas, curvadas o que se parten. Reserva tu cita online.",
    "eyebrow":"Nivelación",
    "h1":"Nivelación de uñas en Fuenlabrada y Humanes",
    "intro":"El punto intermedio entre el semipermanente y las uñas esculpidas: refuerza tu uña y corrige su forma, sin alargarla.",
    "desde":"27 €", "dura":"50 min", "aguanta":"3 semanas",
    "cuerpo":[
      ("Para quién es",
       "<p>Para quien tiene la uña fina y se le parte, para quien la tiene curvada o en pico y quiere verla recta, y para quien se cansa de que el semipermanente le dure poco porque su uña flexiona demasiado.</p>"
       "<p>No alarga. Si quieres largo, son <a href=\"unas-de-gel-y-acrilico.html\">uñas de gel o acrílico</a>; si tu uña está sana y solo quieres color, con la <a href=\"manicura-semipermanente.html\">manicura semipermanente</a> te sobra.</p>"),
      ("Qué hacemos",
       "<p>Usamos una <b>base rubber</b>, un gel más denso que el esmalte normal, para construir una capa fina que iguala la superficie de la uña y le da estructura donde no la tiene. Encima, color liso. La cita son 50 minutos.</p>"
       "<p>El resultado no canta: la uña parece tuya, solo que recta y resistente.</p>"),
      ("Cuánto aguanta",
       "<p>Unas tres semanas, como el semipermanente, pero sin el típico salto en la punta que aparece en las uñas que flexionan mucho.</p>"),
    ],
    "precios":[
      ("Nivelación","Nivelar la uña con base rubber y esmaltar color liso · 50 min","27 €"),
      ("Esmaltado semipermanente color liso","Si tu uña no necesita refuerzo · 40 min","14,90 €"),
      ("Reparar 1 uña en semi","","1,50 €"),
    ],
    "faq":[
      ("¿La nivelación alarga la uña?","No. Refuerza y corrige la forma de la uña que ya tienes. Para alargar hay que esculpir con gel o acrílico."),
      ("¿En qué se diferencia del semipermanente normal?","En que debajo del color lleva una base rubber que iguala la superficie y aguanta la flexión. En una uña fina o curvada, el semipermanente solo se salta antes."),
      ("¿Sirve para uñas que se parten?","Es justo su razón de ser: le da a la uña la estructura que le falta mientras crece."),
      ("¿Cuánto dura la cita?","50 minutos."),
    ],
  },

  # ---- Tres páginas nuevas (20-12-2026). Sin URL vieja (`slug`): nacen ya por salón.
  # Precios y duraciones de la carta real de cada salón en Lanzo (API pública,
  # 20-12-2026). Lo que solo hace un salón va en `precios_sede` / `extra_sede`.
  {
    "id":"pedicura",
    "nav":"Pedicura",
    "desc":"Pedicura en Luluca Nails: desde cortar y limar con masaje (10,90 €) hasta la pedicura Deluxe Spa, con esmalte tradicional o semipermanente en pies. Reserva online.",
    "eyebrow":"Pies",
    "intro":"Desde un arreglo rápido de cortar, limar y masaje hasta la pedicura Deluxe Spa, la más completa de nuestra carta. Con esmalte tradicional o semipermanente, como prefieras.",
    "desde":"10,90 €", "dura":"15 a 75 min", "aguanta":"El semi en pies, más que en manos",
    "dura_sede":{"huma":"15 a 90 min"},
    "cuerpo":[
      ("Qué pedicura te toca",
       "<p>Depende de lo que busques. Si solo quieres los pies arreglados, <b>cortar y limar con cinco minutos de masaje</b> son 15 minutos. Si quieres color, el esmaltado en pies se hace con esmalte <b>tradicional</b> o <b>semipermanente</b>. Y si quieres el tratamiento entero, la <b>pedicura Deluxe Spa</b> es la más completa de la carta: lleva un <b>tratamiento jelly con colágeno</b>, exfoliación, hidratación y rebajar durezas, y termina sin esmaltar, con esmalte tradicional o con semipermanente.</p>"
       "<p>¿Quieres manos y pies a la vez? Tenemos un <b>combo exprés de semipermanente en manos y pies</b> en una sola cita de una hora.</p>"),
      ("Si vienes con los pies pintados",
       "<p>No pasa nada: la carta tiene la retirada del semipermanente de pies, sola o junto con el esmalte nuevo. Elige en la reserva la opción que la incluye y así te guardamos el tiempo que hace falta.</p>"
       "<p>Para el dedo gordo, si la uña está rota o muy dañada, hacemos <b>uñas acrílicas en los dedos grandes</b> del pie.</p>"),
      ("Cuánto aguanta el color",
       "<p>En los pies la uña crece más despacio que en las manos, así que el semipermanente suele durar bastante más que en la manicura. El esmalte tradicional es más delicado: perfecto para un evento o si te gusta cambiar de color a menudo.</p>"),
    ],
    "precios":[
      ("Cortar y limar uñas de pies + masaje","5 minutos de masaje · 15 min","10,90 €"),
      ("Esmaltado tradicional pies","· 30 min","17,90 €"),
      ("Esmaltado semipermanente color liso pies","· 30 min","18,90 €"),
      ("Retirar semipermanente pies","· 30 min","9 €"),
      ("Retirar semipermanente pies + esmalte tradicional","· 30 min","21,90 €"),
      ("Retirar semi + pedicura tradicional completa","· 60 min","27 €"),
      ("Pedicura Deluxe Spa sin esmaltado","· 60 min","28,90 €"),
      ("Pedicura Deluxe Spa + esmalte tradicional","","33 €"),
      ("Pedicura Deluxe Spa","","35 €"),
      ("Combo semipermanente manos y pies exprés","Las dos cosas en una cita · 60 min","33,80 €"),
      ("Uñas acrílicas dedos grandes pies","· 30 min","10 €"),
    ],
    "faq":[
      ("¿Qué incluye la pedicura Deluxe Spa?","Un tratamiento jelly con colágeno, exfoliación, hidratación y rebajar durezas. Según la que elijas, terminamos sin esmaltar, con esmalte tradicional o con semipermanente."),
      ("¿Tengo que venir con las uñas de los pies limpias?","No. Si llevas semipermanente, reserva la opción con retirada y te lo quitamos en la misma cita."),
      ("¿Semipermanente o tradicional en los pies?","El semipermanente sale seco y aguanta mucho más; el tradicional es más rápido de cambiar. Si no sabes cuál, pregúntanos al llegar."),
      ("¿Puedo hacerme manos y pies a la vez?","Sí: el combo exprés de semipermanente en manos y pies es una sola cita de una hora."),
      ("¿Puedo reservar sin llamar?","Sí. Eliges servicio y hora en la agenda de esta página y la cita queda confirmada al momento, con recordatorio automático."),
    ],
  },
  {
    "id":"cejas-y-pestanas",
    "nav":"Cejas y pestañas",
    "desc":"Cejas con hilo desde 10,50 €, laminado de cejas y pestañas y extensiones pelo a pelo, efecto rímel y 2D-3D en Luluca Nails. Reserva online.",
    "eyebrow":"Cejas y pestañas",
    "intro":"Depilación con hilo, laminado de cejas y pestañas, lifting, y extensiones de pestañas pelo a pelo, efecto rímel o 2D-3D, con sus rellenos.",
    "desde":"10,50 €", "dura":"15 min (cejas con hilo)", "aguanta":"Según el servicio",
    "cuerpo":[
      ("Cejas con hilo",
       "<p>La depilación con hilo no usa cera: se quita el vello con un hilo de algodón, pelo a pelo y con mucha precisión. Por eso va tan bien para dar forma a la ceja. Las cejas son 15 minutos, y se pueden sumar labio, frente, mejillas, patillas o la cara completa.</p>"),
      ("Laminado de cejas y de pestañas",
       "<p>El laminado ordena y fija la dirección del pelo que ya tienes: las cejas se ven más pobladas y peinadas, y las pestañas más elevadas, sin extensiones. Se puede hacer con tinte para que el pelo se vea más intenso.</p>"),
      ("Extensiones de pestañas",
       "<p>Tres estilos, de más natural a más intenso: <b>pelo a pelo</b>, <b>efecto rímel</b> y <b>2D-3D</b>. La primera puesta son unas dos horas. Para mantenerlas hacemos <b>rellenos</b>, que llevan menos tiempo y cuestan menos que empezar de cero.</p>"
       "<p>Si alguna vez has tenido reacción a un tinte o a un pegamento cosmético, dínoslo antes de la cita.</p>"),
      ("Lifting de pestañas",
       "<p>El lifting riza tu pestaña natural desde la raíz, sin extensiones. Se hace solo o con tinte, para que la pestaña se vea más oscura.</p>"),
    ],

    "precios":[
      ("Depilación con hilo cejas","· 15 min","10,50 €"),
      ("Combo cejas y labio","Con hilo · 30 min","17 €"),
      ("Cara completa con hilo","· 30 min","33 €"),
      ("Laminado de cejas o pestañas","· 45 min","35 €"),
      ("Laminado de cejas o pestañas con tinte","","38 €"),
      ("Extensiones pelo a pelo","Primera puesta · 120 min","40 €"),
      ("Extensiones efecto rímel","Primera puesta · 120 min","45 €"),
      ("Extensiones 2D-3D","Primera puesta · 120 min","50 €"),
      ("Relleno pelo a pelo","· 90 min","30 €"),
      ("Relleno efecto rímel","· 90 min","35 €"),
      ("Relleno 2D-3D","· 90 min","45 €"),
    ],
    "precios_sede":{
      "huma":[("Lifting de pestañas","· 45 min","30 €"),
              ("Lifting de pestañas + tinte","· 60 min","37 €")],
      "fuen":[("Lifting de pestañas","Pídelo por WhatsApp · 45 min","30 €"),
              ("Lifting de pestañas + tinte","Pídelo por WhatsApp · 60 min","37 €")],
    },
    "faq":[
      ("¿La depilación con hilo duele?","Se nota un pellizco rápido, parecido a la pinza, pero es muy precisa y no usa cera caliente."),
      ("¿Laminado o extensiones?","El laminado trabaja con tu propio pelo y no añade nada; las extensiones suman pestañas y volumen. Si dudas, pregúntanos en el salón."),
      ("¿Cada cuánto hay que rellenar las extensiones?","Depende de cómo se te caiga la pestaña natural. El relleno se hace cuando empiezan a verse huecos, antes de que haga falta una puesta nueva."),
      ("¿Puedo reservar sin llamar?","Sí. Eliges servicio y hora en la agenda de esta página y la cita queda confirmada al momento, con recordatorio automático."),
    ],
  },
  {
    "id":"gemas-dentales",
    "nav":"Gemas dentales",
    "desc":"Gemas dentales en Luluca Nails: un brillo en tu sonrisa por 30 €, o la gema mariposa por 75 €. Se pega sobre el diente, en 30 minutos. Reserva online.",
    "eyebrow":"Estética",
    "intro":"Un pequeño brillo en tu sonrisa. La gema se pega sobre la superficie del diente, sin agujerear ni limar, en una cita de media hora.",
    "desde":"30 €", "dura":"30 min", "aguanta":"Según lo cuides",
    "cuerpo":[
      ("Qué es una gema dental",
       "<p>Es un pequeño cristal que se pega sobre el esmalte del diente, normalmente en uno de los de delante para que se vea al sonreír. No se taladra ni se lima el diente: se adhiere por fuera.</p>"
       "<p>Tenemos dos: la <b>gema dental</b> clásica y la <b>gema mariposa</b>, más llamativa.</p>"),
      ("Cómo es la cita",
       "<p>Media hora. Eliges la gema y el diente, la colocamos y sales con ella puesta. Te contamos en el momento cómo cuidarla los primeros días.</p>"),
      ("Cuánto dura",
       "<p>Depende mucho del cuidado de cada persona: de lo que comas y de cómo te cepilles. Y si un día quieres quitarla, la retira el odontólogo, no el salón.</p>"),
    ],
    "precios":[
      ("Gema dental","· 30 min","30 €"),
      ("Gema dental mariposa","· 30 min","75 €"),
    ],
    "faq":[
      ("¿Duele ponerse una gema dental?","No. La gema se pega sobre el diente, no se agujerea ni se lima."),
      ("¿Se puede quitar?","Sí, pero la retira el odontólogo, no el salón."),
      ("¿Cuánto dura una gema dental?","Depende mucho del cuidado de cada persona: de lo que comas y de cómo te cepilles."),
      ("¿Cuánto tarda?","Media hora, y sales con la gema puesta."),
      ("¿Puedo reservar sin llamar?","Sí. Eliges servicio y hora en la agenda de esta página y la cita queda confirmada al momento, con recordatorio automático."),
    ],
  },
]

H2 = '<h2 style="font-family:\'Cormorant Garamond\',serif;font-size:clamp(26px,3.4vw,34px);color:var(--forest);margin:%s">%s</h2>'

def url_guia(g, k):
    return "%s%s/" % (url_sede(k), g["id"])

def _en_sede(texto, k):
    """El texto de una guía, llevado a un salón: los enlaces entre guías apuntan
    a las del MISMO salón, y «Fuenlabrada y Humanes de Madrid» pasa a ser ese."""
    for o in GUIAS:
        if o.get("slug"): texto = texto.replace('href="%s"' % o["slug"], 'href="%s"' % url_guia(o, k))
    return texto.replace("Fuenlabrada y Humanes de Madrid", SEDES[k]["localidad"]) \
                .replace("Fuenlabrada y Humanes", SEDES[k]["localidad"])

def build_guia(g, k):
    """La página de un servicio EN UN SALÓN: /fuenlabrada/manicura-semipermanente/.
    El cuerpo explicativo es el de la guía; lo que es de ese salón —dirección,
    horario, WhatsApp, agenda ya elegida, reseñas de su ficha— va arriba.
    Si el salón no tiene texto propio, noindex (ver SEDES)."""
    s = SEDES[k]
    loc = s["localidad"]
    titulo = "%s en %s | Luluca Nails" % (g.get("nombre", g["nav"]), loc)
    desc = _en_sede(g["desc"], k)
    h1 = "%s en %s" % (g.get("nombre", g["nav"]), loc)
    robots = None if (s["texto_propio"] or k in g.get("extra_sede", {})) else "noindex, follow"
    cuerpo = list(g["cuerpo"]) + ([g["extra_sede"][k]] if k in g.get("extra_sede", {}) else [])
    bloques = "".join(H2 % ("34px 0 12px", t) + _en_sede(b, k) for t, b in cuerpo)
    dura = g.get("dura_sede", {}).get(k, g["dura"])
    filas = "".join(
      '<div class="g-fila"><div><b>%s</b>%s</div><span class="g-precio">%s</span></div>'
      % (n, ("<small>" + d + "</small>" if d else ""), pr)
      for n, d, pr in g["precios"] + g.get("precios_sede", {}).get(k, []))
    faqs = "".join('<details class="g-faq"><summary>%s</summary><p>%s</p></details>' % (q, _en_sede(a, k))
                   for q, a in g["faq"])
    otra = [o for o in SEDES if o != k][0]
    rev = REVIEWS_SEDE[k]
    grafo = negocios_grafo(k) + [
      migas(("Inicio","/"), ("Luluca Nails "+loc, url_sede(k)), (g["nav"], url_guia(g, k))),
      {"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,
        "acceptedAnswer":{"@type":"Answer","text":_en_sede(a, k)}} for q, a in g["faq"]]},
    ]
    body = f"""{header(k)}
<section class="page-hero"><span class="eyebrow"><a href="{url_sede(k)}" style="color:inherit">Luluca Nails {loc}</a> · {g['eyebrow']}</span><h1>{h1}</h1><p>{g['intro']}</p></section>
<section class="sec-pad" style="padding-top:20px"><div class="wrap" style="max-width:860px">
  <div class="g-datos">
    <div><span>Desde</span><b>{g['desde']}</b></div>
    <div><span>La cita dura</span><b>{dura}</b></div>
    <div><span>Te aguanta</span><b>{g['aguanta']}</b></div>
    <div><span>Dónde</span><b>{s['calle']}, {loc}</b></div>
  </div>
  <p style="margin:16px 0 0;color:var(--muted);font-size:14.5px">Salón de {loc}: {s['horario']} · <a href="tel:{s['tel']}">{s['tel_ver']}</a> · <b style="color:var(--forest)"><span data-rev-score="{k}">{_num(rev['rating'])}</span>★</b> en Google (<span data-rev-count="{k}">{rev['count']}</span> reseñas) · <a href="{s['wa']}" target="_blank" rel="noopener">WhatsApp</a></p>
  <div class="g-cuerpo">{bloques}</div>
  {H2 % ("40px 0 14px", "Precios")}
  <div class="g-precios">{filas}</div>
  <div class="disc" style="margin:14px 0 0">Precios de la carta del salón de {loc}. Las duraciones son aproximadas: te confirmamos el tiempo exacto al reservar.</div>
  {H2 % ("40px 0 14px", "Preguntas frecuentes")}
  {faqs}
  {tira_guias(g['id'], k)}
  <p style="margin-top:18px;color:var(--muted);font-size:14.5px">¿Te pilla mejor el otro salón? <a href="{url_guia(g, otra)}">{g['nav']} en {SEDES[otra]['localidad']}</a>. ¿Buscas otra cosa? Mira la <a href="servicios.html">carta completa</a> o la <a href="galeria.html">galería de trabajos</a>.</p>
</div></section>
<section class="booking sec-pad" id="reservar" style="background:#eef1ec"><div class="wrap" style="align-items:start;max-width:760px;display:block">
  <div style="text-align:center;margin-bottom:18px"><span class="eyebrow">Reserva online</span><h2 style="font-size:clamp(28px,4vw,40px);color:var(--forest);margin:10px 0 6px">Reserva en {loc}</h2><p style="color:var(--muted)">La agenda del salón de {loc}. Confirmación al momento y recordatorio automático.</p></div>
  {widget_reserva(k)}
</div></section>
{footer()}{mobilebar(k)}{scripts()}"""
    return head(titulo, desc, _jsonld_script(grafo), robots=robots, locale=k) + body

def build_sede(k):
    """La página de un salón: /fuenlabrada/ y /humanes-de-madrid/. Es la que
    enlaza su ficha de Google. Todo lo que hay aquí es de ese salón: dirección,
    horario, teléfono, nota y reseñas de su ficha, mapa y agenda ya elegida."""
    s = SEDES[k]
    loc = s["localidad"]
    otra = [o for o in SEDES if o != k][0]
    rev = REVIEWS_SEDE[k]
    titulo = "Salón de uñas en %s · Luluca Nails" % loc
    desc = ("Luluca Nails %s: %s. Manicura semipermanente, uñas de gel y acrílico, nivelación, "
            "pedicura, cejas y pestañas. %s. Reserva online." % (loc, s["dir"], s["horario"]))
    servicios = "".join(
      '<a class="cat" href="%s"><div class="c-body"><h3>%s</h3><p>Desde %s · %s</p><span class="more">Ver %s en %s →</span></div></a>'
      % (url_guia(g, k), g["nav"], g["desde"], g.get("dura_sede", {}).get(k, g["dura"]), g["nav"].lower(), loc) for g in GUIAS)
    grafo = negocios_grafo(k) + [migas(("Inicio","/"), ("Luluca Nails "+loc, url_sede(k)))]
    sobre = "".join(H2 % ("34px 0 12px", t) + b for t, b in s.get("sobre", []))
    faq = s.get("faq", [])
    if faq:
        grafo.append({"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,
          "acceptedAnswer":{"@type":"Answer","text":a}} for q, a in faq]})
    bloque_sobre = (f'<section class="sec-pad" style="padding-top:10px"><div class="wrap" style="max-width:860px"><div class="g-cuerpo">{sobre}</div>'
        + ((H2 % ("40px 0 14px", "Preguntas sobre el salón de " + loc)) + "".join(
            '<details class="g-faq"><summary>%s</summary><p>%s</p></details>' % (q, a) for q, a in faq) if faq else "")
        + '</div></section>') if (sobre or faq) else ""
    body = f"""{header(k)}
<section class="page-hero"><span class="eyebrow">Luluca Nails · {s['pill']}</span><h1>Salón de uñas en {loc}</h1><p>{s['presentacion']}</p>
  <p class="hero-actions" style="justify-content:center;margin-top:18px"><a href="#reservar" class="btn btn-gold">{CAL_ICON} Reservar en {loc}</a> <a href="{s['wa']}" target="_blank" rel="noopener" class="btn btn-wa">{WA_ICON} WhatsApp</a></p></section>
<section class="sec-pad" style="padding-top:10px"><div class="wrap" style="max-width:960px">
  <div class="contact-grid">
    <div class="contact-card">
      <h2 style="font-family:'Cormorant Garamond',serif;color:var(--forest);font-size:28px;margin:0 0 4px">Lo esencial en {loc}</h2>
      <div class="contact-row"><b>Dirección:</b>&nbsp;{s['dir']} ({s['cp']})</div>
      <div class="contact-row"><b>Horario:</b>&nbsp;{s['horario']}</div>
      <div class="contact-row"><b>Teléfono:</b>&nbsp;<a href="tel:{s['tel']}">{s['tel_ver']}</a></div>
      <div class="contact-row"><b>En Google:</b>&nbsp;<span><span data-rev-score="{k}">{_num(rev['rating'])}</span>★ · <span data-rev-count="{k}">{rev['count']}</span> reseñas · <a href="{s['resenas_google']}" target="_blank" rel="noopener">leerlas</a></span></div>
      <div class="contact-actions">
        <a href="{s['wa']}" target="_blank" rel="noopener" class="btn btn-wa">{WA_ICON} WhatsApp</a>
        <a href="tel:{s['tel']}" class="btn btn-ghost">Llamar</a>
        <a href="{s['maps']}" target="_blank" rel="noopener" class="btn btn-ghost">Cómo llegar</a>
      </div>
    </div>
    <div class="map-embed"><iframe loading="lazy" title="Mapa de Luluca Nails {loc}" src="{s['mapa_embed']}"></iframe></div>
  </div>
</div></section>
<section class="cats sec-pad"><div class="wrap">
  <div class="head"><span class="eyebrow">Qué hacemos en {loc}</span><h2>Servicios del salón de {loc}</h2><p>Uñas, pies, nail art, cejas y pestañas, depilación con hilo y gemas dentales. Precios en la <a href="servicios.html">carta completa</a>.</p></div>
  <div class="cat-grid">{servicios}</div>
</div></section>
{bloque_sobre}
<section class="booking sec-pad" id="reservar" style="background:#eef1ec"><div class="wrap" style="align-items:start;max-width:760px;display:block">
  <div style="text-align:center;margin-bottom:18px"><span class="eyebrow">Reserva online</span><h2 style="font-size:clamp(28px,4vw,40px);color:var(--forest);margin:10px 0 6px">Reserva en {loc}</h2><p style="color:var(--muted)">Confirmación al momento y recordatorio automático.</p></div>
  {widget_reserva(k)}
</div></section>
<section class="sec-pad" style="padding-top:30px"><div class="wrap" style="max-width:860px;text-align:center">
  <p style="color:var(--muted)">También estamos en <a href="{url_sede(otra)}"><b>{SEDES[otra]['localidad']}</b></a> ({SEDES[otra]['dir']}), con su propia agenda.</p>
</div></section>
{footer()}{mobilebar(k)}{scripts()}"""
    return head(titulo, desc, _jsonld_script(grafo), locale=k) + body

def redireccion(destino):
    """GitHub Pages no sabe hacer un 301. Lo que hace las veces: un refresco
    inmediato (Google lo trata como redirección permanente) y el canonical a la
    dirección nueva. Para las URL viejas de las guías, que ya estaban indexadas."""
    url = SITE_URL + destino
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8">
<title>Esta página se ha movido · Luluca Nails</title>
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={destino}">
<script>location.replace("{destino}"+location.hash)</script>
</head><body><p>Esta página se ha movido a <a href="{destino}">{url}</a>.</p></body></html>
"""

# ---------- GALERÍA ----------
def build_galeria():
    imgs=[f"assets/img/work/work-{i}.jpg" for i in range(1,9)]+["assets/img/cat-manicura.jpg","assets/img/cat-esculpidas.jpg","assets/img/cat-nailart.jpg","assets/img/hero.jpg"]
    tiles="".join([f'<div class="gal" onclick="openLb(\'{s}\')"><img src="{s}" alt="Trabajo de Luluca Nails" loading="lazy"></div>' for s in imgs])
    body=f"""{header('galeria')}
<section class="page-hero"><span class="eyebrow">Nuestro trabajo</span><h1>Galería</h1><p>Diseños reales hechos en Luluca. Toca una foto para verla más grande.</p></section>
<section class="gallery sec-pad" style="background:var(--cream)"><div class="wrap"><div class="gal-grid">{tiles}</div>
<p class="center" style="margin-top:34px"><a href="index.html#reservar" class="btn btn-primary">Reserva tu cita</a></p></div></section>
{footer()}{mobilebar()}{scripts()}"""
    return head("Nail art y diseños de uñas | Luluca Nails Fuenlabrada","Galería de trabajos reales de Luluca Nails en Fuenlabrada y Humanes: nail art, francesa, ojo de gato, baby boomer y manicura semipermanente.")+body

# ---------- CONTACTO ----------
def build_contacto():
    c=CLIENT
    body=f"""{header('contacto')}
<section class="page-hero"><span class="eyebrow">Contacto</span><h1>Hablamos cuando quieras</h1><p>Escríbenos por WhatsApp o email, o pásate por el salón. Estaremos encantadas de atenderte.</p></section>
<section class="sec-pad" style="padding-top:30px"><div class="wrap">
  <div class="contact-grid">
    <div class="contact-card">
      <h3>Fuenlabrada</h3>
      <div class="cc-sub">Salón principal</div>
      <div class="contact-row"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg> {c['fuen_addr']}</div>
      <div class="contact-row"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3-8.6A2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.2a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg> {c['phone_display']}</div>
      <div class="contact-row"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg> {c['email']}</div>
      <div class="contact-row"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg> {c['fuen_hours']}</div>
      <div class="contact-actions">
        <a href="{c['whatsapp']}" target="_blank" rel="noopener" class="btn btn-wa">{WA_ICON} WhatsApp</a>
        <a href="tel:{c['tel']}" class="btn btn-ghost">Llamar</a>
        <a href="mailto:{c['email']}" class="btn btn-ghost">Email</a>
      </div>
    </div>
    <div class="map-embed"><iframe loading="lazy" src="https://www.google.com/maps?q=Calle%20Escocia%201,%20Fuenlabrada&output=embed"></iframe></div>
    <div class="contact-card">
      <h3>Humanes de Madrid</h3>
      <div class="cc-sub">Nuestro segundo salón</div>
      <div class="contact-row"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg> {c['huma_addr']}</div>
      <div class="contact-row"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3-8.6A2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.2a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg> {c['huma_phone_display']}</div>
      <div class="contact-row"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg> {c['huma_hours']}</div>
      <div class="contact-actions">
        <a href="{c['huma_whatsapp']}" target="_blank" rel="noopener" class="btn btn-wa">{WA_ICON} WhatsApp</a>
        <a href="tel:{c['huma_tel']}" class="btn btn-ghost">Llamar</a>
      </div>
    </div>
    <div class="map-embed"><iframe loading="lazy" src="https://www.google.com/maps?q=Avenida%20Campo%20Hermoso%2044,%20Humanes%20de%20Madrid&output=embed"></iframe></div>
  </div>
</div></section>
{footer()}{mobilebar()}{scripts()}"""
    return head("Contacto y horarios | Luluca Nails Fuenlabrada y Humanes","Dirección, teléfono, WhatsApp y horarios de los dos salones de Luluca Nails: Calle Escocia 1 (Fuenlabrada) y Avenida Campo Hermoso 44 (Humanes de Madrid).",negocios_jsonld())+body

AVISO_BODY = r"""<h2>1. Datos identificativos</h2>
<p>En cumplimiento de la Ley 34/2002 de Servicios de la Sociedad de la Información y de Comercio Electrónico (LSSICE), se informan los datos del titular de este sitio web:</p>
<ul>
<li><b>Titular:</b> Shirley Andrea Blanco Cardenas</li>
<li><b>NIF/CIF:</b> 60304664K</li>
<li><b>Nombre comercial:</b> Luluca Nails</li>
<li><b>Domicilio:</b> Calle Escocia 1, 28942 Fuenlabrada (Madrid)</li>
<li><b>Correo electrónico:</b> info@lulucanails.com &nbsp;·&nbsp; <b>Teléfono:</b> +34 690 06 27 62</li>
</ul>
<h2>2. Objeto</h2>
<p>Este sitio web informa sobre los servicios de belleza de Luluca Nails y permite la reserva de citas online.</p>
<h2>3. Alojamiento y reservas</h2>
<p>El sitio se aloja en GitHub Pages (GitHub, Inc.). El sistema de reservas y la agenda están gestionados por Lanzo, que actúa como encargado del tratamiento por cuenta del titular.</p>
<h2>4. Propiedad intelectual</h2>
<p>Los contenidos, textos, imágenes, logotipos y elementos de diseño pertenecen a sus respectivos titulares y no pueden reproducirse sin autorización.</p>
<h2>5. Responsabilidad</h2>
<p>El titular no se responsabiliza de los daños derivados del uso indebido del sitio ni de interrupciones ajenas a su control.</p>
<h2>6. Legislación aplicable</h2>
<p>Estas condiciones se rigen por la legislación española.</p>"""
PRIV_BODY = r"""<p>En Luluca Nails cuidamos la protección de tus datos. Esta política explica cómo tratamos la información que nos facilitas, conforme al Reglamento (UE) 2016/679 (RGPD) y la Ley Orgánica 3/2018 (LOPDGDD).</p>
<h2>1. Responsable del tratamiento</h2>
<ul>
<li><b>Responsable:</b> Shirley Andrea Blanco Cardenas — NIF/CIF 60304664K</li>
<li><b>Domicilio:</b> Calle Escocia 1, 28942 Fuenlabrada (Madrid)</li>
<li><b>Correo electrónico:</b> info@lulucanails.com</li>
</ul>
<h2>2. Qué datos tratamos</h2>
<p>Los que nos facilitas al reservar una cita o contactar: nombre y apellidos, teléfono y, en su caso, el servicio y la fecha elegidos. Si te escribimos por WhatsApp, también el número y el contenido de esa conversación.</p>
<h2>3. Para qué los usamos y base legal</h2>
<ul>
<li>Gestionar tu reserva y tu cita — base: la prestación del servicio que solicitas.</li>
<li>Enviarte confirmaciones y recordatorios de tu cita (WhatsApp, SMS o teléfono) — base: la prestación del servicio y el interés legítimo en evitar olvidos.</li>
<li>Atenderte y responder a tus consultas — base: tu consentimiento.</li>
</ul>
<h2>4. Conservación</h2>
<p>Conservamos tus datos mientras dure la relación y, después, durante los plazos legalmente exigibles; luego se suprimen o anonimizan.</p>
<h2>5. Destinatarios</h2>
<p>No vendemos tus datos. Para prestar el servicio trabajamos con proveedores que actúan como encargados del tratamiento:</p>
<ul>
<li><b>Lanzo</b> — sistema de reservas y agenda.</li>
<li><b>Meta Platforms (WhatsApp)</b> — envío de confirmaciones y recordatorios.</li>
<li><b>Google</b> — mapa de ubicación y reseñas mostradas en la web.</li>
<li><b>GitHub</b> — alojamiento del sitio web.</li>
</ul>
<p>Algunos proveedores pueden implicar transferencias internacionales de datos, amparadas en las garantías del RGPD (p. ej. cláusulas contractuales tipo).</p>
<h2>6. Tus derechos</h2>
<p>Puedes ejercer acceso, rectificación, supresión, oposición, limitación y portabilidad escribiendo a info@lulucanails.com. Si consideras que no atendemos bien tu solicitud, puedes reclamar ante la Agencia Española de Protección de Datos (www.aepd.es).</p>
<h2>7. Seguridad y menores</h2>
<p>Aplicamos medidas para proteger tus datos. Este sitio no se dirige a menores de 14 años sin el consentimiento de sus tutores.</p>"""
COOKIES_BODY = r"""<p>Esta web utiliza cookies y tecnologías similares para funcionar correctamente y mejorar tu experiencia.</p>
<h2>1. Qué son</h2>
<p>Pequeños archivos que se guardan en tu dispositivo al navegar. Sirven para recordar preferencias y para que funciones como el mapa o el calendario de reservas trabajen bien.</p>
<h2>2. Cookies que utilizamos</h2>
<ul>
<li><b>Técnicas / necesarias:</b> imprescindibles para que la web y el sistema de reservas funcionen.</li>
<li><b>De terceros:</b> al mostrar el mapa y las fuentes de Google y el calendario de reservas de Lanzo, estos servicios pueden instalar cookies propias.</li>
</ul>
<p>No utilizamos cookies publicitarias ni de perfilado.</p>
<h2>3. Cómo gestionarlas</h2>
<p>Puedes permitir, bloquear o eliminar las cookies desde la configuración de tu navegador (Chrome, Safari, Firefox, Edge…). Desactivar algunas puede afectar al funcionamiento de la web.</p>"""

def legal_page(title, desc, body_html):
    body = f"""{header('')}
<section class="sec-pad"><div class="wrap" style="max-width:820px">
  <p style="margin-bottom:10px"><a href="index.html" style="color:var(--gold);text-decoration:none;font-size:14px">← Volver al inicio</a></p>
  <h1 style="font-family:'Cormorant Garamond',serif;color:var(--forest);font-size:clamp(30px,4vw,44px);margin:4px 0 6px">{title}</h1>
  <p style="color:var(--muted);font-size:13px;margin-bottom:26px">Última actualización: agosto de 2026</p>
  <div class="legal-body">{body_html}</div>
</div></section>
{footer()}{mobilebar()}{scripts()}"""
    # noindex: el aviso legal salía como enlace de sitio en las búsquedas de la
    # marca, enseñando nombre y NIF de la titular. Sigue enlazado en el pie (lo
    # exige la LSSI); solo deja de pedirse a Google que lo enseñe.
    return head(title+" — Luluca Nails", desc, robots="noindex, follow")+body

def ruta_publica(path):
    """«index.html» → «/», «fuenlabrada/index.html» → «/fuenlabrada/»."""
    if path == "index.html": return "/"
    if path.endswith("/index.html"): return "/" + path[:-len("index.html")]
    return "/" + path

def canonical_block(path):
    """Metadatos sociales y canonical. Se inyectan aqui, en el escritor, para no
    tocar las 5 llamadas a head(). Sin esto, cada enlace compartido por WhatsApp
    sale como tarjeta sin foto."""
    url = SITE_URL + ruta_publica(path)
    a = '<meta property="og:type" content="website">'
    return a + "\n" + "\n".join([
      '<meta property="og:site_name" content="Luluca Nails">',
      '<meta property="og:locale" content="es_ES">',
      '<meta property="og:url" content="%s">' % url,
      '<meta property="og:image" content="%s/assets/img/hero.jpg">' % SITE_URL,
      '<meta name="twitter:card" content="summary_large_image">',
      '<link rel="canonical" href="%s">' % url,
    ])

# Lo que se ha escrito y si se pide a Google que lo indexe: de aquí sale el sitemap.
ESCRITAS = []   # (ruta pública, indexable)

# Bots de buscadores de IA, nombrados uno a uno: «Allow: /» ya los deja pasar,
# pero hay quien solo mira su propia línea, y así consta que es a propósito.
BOTS_IA = ["OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot", "ClaudeBot",
           "Claude-SearchBot", "Google-Extended", "Applebot-Extended", "Bingbot"]

def write_sitemap(fecha):
    """Sitemap con solo lo indexable (fuera las legales, las páginas noindex de
    Humanes y las direcciones viejas que redirigen) y robots con los bots de IA."""
    prioridad = lambda r: "1.0" if r == "/" else ("0.9" if r in [url_sede(k) for k in SEDES] else
                          ("0.8" if r.count("/") == 3 else "0.6"))
    urls = "".join(
      "  <url><loc>%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>\n"
      % (SITE_URL + r, fecha, prioridad(r)) for r, ok in ESCRITAS if ok)
    open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write(
      '<?xml version="1.0" encoding="UTF-8"?>\n'
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    robots = "User-agent: *\nAllow: /\n\n" + "".join("User-agent: %s\nAllow: /\n\n" % b for b in BOTS_IA)
    open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8").write(
      robots + "Sitemap: %s/sitemap.xml\n" % SITE_URL)
    print("wrote sitemap.xml (%d URL) y robots.txt" % sum(1 for _, ok in ESCRITAS if ok))

def write_llms():
    """/llms.txt: quién es Luluca, en texto llano, para los buscadores de IA.
    Solo datos que están en esta web y en la carta: nada que no se pueda comprobar."""
    L = ["# Luluca Nails", "",
         "> Salón de uñas, cejas y pestañas con dos salones en el sur de Madrid: Fuenlabrada y Humanes de Madrid. "
         "Manicura semipermanente, uñas de gel y acrílico, nivelación, pedicura, nail art, cejas, pestañas, "
         "depilación con hilo y gemas dentales. Esmaltes 100% veganos. Misma carta y mismos precios en los dos salones; "
         "cada uno con su agenda, su teléfono y su WhatsApp. Reserva online en " + SITE_URL + "/", ""]
    L += ["## Salones", ""]
    for k, x in SEDES.items():
        r = REVIEWS_SEDE[k]
        L.append("- [Luluca Nails %s](%s%s): %s, %s. Horario: %s. Teléfono: %s. Google: %s★ (%d reseñas)."
                 % (x["localidad"], SITE_URL, url_sede(k), x["dir"], x["cp"], x["horario"], x["tel_ver"],
                    _num(r["rating"]), r["count"]))
    L += ["", "## Servicios", ""]
    for g in GUIAS:
        L.append("- [%s](%s%s): desde %s, cita de %s, aguanta %s." % (g["nav"], SITE_URL, url_guia(g, "fuen"),
                 g["desde"], g["dura"], g["aguanta"]))
    L += ["- [Carta completa con precios](%s/servicios.html)" % SITE_URL,
          "", "## Direcciones", "",
          "- Página de cada salón: %s/<salón>/ (fuenlabrada, humanes-de-madrid)" % SITE_URL,
          "- Cada servicio en cada salón: %s/<salón>/<servicio>/" % SITE_URL, ""]
    open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8").write("\n".join(L))
    print("wrote llms.txt")

# Sin tocar lo que va entre comillas simples del JavaScript del widget
# (`href="'+WA+'"`): eso no es una dirección, es un trozo de cadena.
_NO_ABS = re.compile(r'(href|src)="(?!(?:https?:|mailto:|tel:|#|/|data:|javascript:|\'|"))')

def absolutas(html):
    """Todas las direcciones internas desde la raíz. Antes eran relativas
    («assets/…», «servicios.html»), que solo funcionan en páginas de primer
    nivel: en /fuenlabrada/… se rompían la hoja de estilos, las fotos y los
    enlaces."""
    html = _NO_ABS.sub(r'\1="/', html)
    html = html.replace('="/index.html', '="/').replace("openLb('assets/", "openLb('/assets/")
    return html

def w(path, html):
    a = '<meta property="og:type" content="website">'
    if a in html and 'rel="canonical"' not in html:
        html = html.replace(a, canonical_block(path), 1)
    html = absolutas(html)
    destino = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    open(destino, "w", encoding="utf-8").write(html)
    ESCRITAS.append((ruta_publica(path), 'name="robots" content="noindex' not in html and 'http-equiv="refresh"' not in html))
    print("wrote", path, len(html)//1024, "KB")

import datetime
w("index.html",build_index())
for _k in SEDES:
    w(SEDES[_k]["carpeta"] + "/index.html", build_sede(_k))
    for _g in GUIAS:
        w("%s/%s/index.html" % (SEDES[_k]["carpeta"], _g["id"]), build_guia(_g, _k))
w("servicios.html",build_servicios())
w("galeria.html",build_galeria())
w("contacto.html",build_contacto())
w("aviso-legal.html",legal_page("Aviso legal","Aviso legal de Luluca Nails, salón de belleza en Fuenlabrada.",AVISO_BODY))
w("privacidad.html",legal_page("Política de privacidad","Política de privacidad de Luluca Nails conforme al RGPD.",PRIV_BODY))
w("cookies.html",legal_page("Política de cookies","Política de cookies de la web de Luluca Nails.",COOKIES_BODY))
# Las guías vivían en la raíz (/manicura-semipermanente.html…) y ya estaban
# indexadas: pasan a ser las de Fuenlabrada, el salón con su texto propio.
for _g in GUIAS:
    if _g.get("slug"):
        w(_g["slug"], redireccion(url_guia(_g, "fuen")))
write_sitemap(datetime.date.today().isoformat())
write_llms()
write_reviews_json(os.path.join(OUT,"reviews.json"))
print("wrote reviews.json")
print("OK")
