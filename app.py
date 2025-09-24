import re
import base64
import requests
import streamlit as st
from urllib.parse import urlparse
import pandas as pd
from datetime import datetime

KG_ENDPOINT = "https://kgsearch.googleapis.com/v1/entities:search"
ID_RE = re.compile(r"^/(m|g)/[0-9a-z_]+$")

def normalize_host(site_url: str) -> str:
    """Normaliza un dominio eliminando protocolo y www"""
    u = site_url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    host = urlparse(u).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host

def host_of(url: str | None) -> str | None:
    """Extrae el host de una URL"""
    if not url:
        return None
    try:
        u = url
        if not u.startswith(("http://", "https://")):
            u = "https://" + u
        h = urlparse(u).netloc.lower()
        if h.startswith("www."):
            h = h[4:]
        return h
    except Exception:
        return None

def _b64url_nopad(b: bytes) -> str:
    """Base64 URL-safe sin padding"""
    return base64.urlsafe_b64encode(b).decode("utf-8").rstrip("=")

def _varint(n: int) -> bytes:
    """Codifica un entero como varint protobuf"""
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)

def cp_token_from_kgid(kgid: str) -> str:
    """Genera token cp/ desde Knowledge Graph ID"""
    if not ID_RE.match(kgid):
        raise ValueError("ID inválido; esperado '/m/...' o '/g/...'")
    payload = kgid.encode("utf-8")
    proto = bytes([0x0A]) + _varint(len(payload)) + payload
    return _b64url_nopad(proto)

def cp_url_from_kgid(kgid: str) -> str:
    """Genera URL de Google Profile desde Knowledge Graph ID"""
    return f"https://profile.google.com/cp/{cp_token_from_kgid(kgid)}"

def extract_id_from_result(result: dict) -> str | None:
    """Extrae ID válido de resultado del Knowledge Graph"""
    kg_id = result.get("@id") or result.get("id")
    if not kg_id:
        return None
    if kg_id.startswith("kg:"):
        kg_id = kg_id[3:]
    return kg_id if ID_RE.match(kg_id) else None

@st.cache_data(show_spinner=False, ttl=1800)
def kg_search(query: str, api_key: str, languages: str, limit: int, types: list[str] | None):
    """Busca entidades en Knowledge Graph API"""
    base_params = {"query": query, "key": api_key, "limit": limit, "languages": languages}

    # Primero intentar sin filtros de tipo
    r = requests.get(KG_ENDPOINT, params=base_params, timeout=20)
    r.raise_for_status()
    items = r.json().get("itemListElement", [])

    # Si no hay suficientes resultados y se especificaron tipos, intentar con tipos
    if len(items) < 5 and types:
        try:
            for t in types:
                params = dict(base_params)
                params["types"] = t
                r = requests.get(KG_ENDPOINT, params=params, timeout=20)
                r.raise_for_status()
                items.extend(r.json().get("itemListElement", []))
        except:
            # Si falla con tipos, usar solo los resultados sin tipos
            pass

    return items

def choose_best_result(items: list[dict], target_host: str):
    """Elige el mejor resultado basado en scoring"""
    brand_hint = target_host.split(".")[0]
    scored = []
    for it in items:
        res = it.get("result", {}) or {}
        kgid = extract_id_from_result(res)
        if not kgid:
            continue
        score = 0.0

        # Dominio exacto en result.url
        res_url_host = host_of(res.get("url"))
        if res_url_host == target_host:
            score += 100.0

        # Dominio en sameAs
        same_as = res.get("sameAs") or []
        if isinstance(same_as, str):
            same_as = [same_as]
        for s in same_as:
            if host_of(s) == target_host:
                score += 40.0
                break

        # Nombre contiene marca
        name = (res.get("name") or "").lower()
        if brand_hint and brand_hint in name:
            score += 5.0

        # Puntaje nativo del resultado
        rs = it.get("resultScore") or 0.0
        score += float(rs)
        scored.append((score, res, kgid))

    if not scored:
        return None
    scored.sort(key=lambda x: x[0], reverse=True)
    _, res, kgid = scored[0]
    return res, kgid

# Configuración de página
st.set_page_config(
    page_title="Generador de URLs de Perfiles - Infobae",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para mejorar la apariencia
st.markdown("""
<style>
    .main-header {
        text-align: center;
        color: #1f77b4;
        padding: 1rem 0;
        border-bottom: 2px solid #e6e6e6;
        margin-bottom: 2rem;
    }
    .result-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #1f77b4;
        margin: 1rem 0;
    }
    .success-card {
        background-color: #d4edda;
        border-left-color: #28a745;
    }
    .warning-card {
        background-color: #fff3cd;
        border-left-color: #ffc107;
    }
    .metric-container {
        text-align: center;
        padding: 1rem;
        background-color: #f1f3f4;
        border-radius: 8px;
        margin: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# Header principal
st.markdown('<h1 class="main-header">🔍 Generador de URLs de Perfiles - Infobae</h1>', unsafe_allow_html=True)
st.markdown('<p style="text-align: center; font-size: 1.2em; color: #666;">Busca perfiles de medios y genera URLs de Google Profile</p>', unsafe_allow_html=True)

# Sidebar con configuración
with st.sidebar:
    st.header("⚙️ Configuración")

    # API Key
    api_key = st.text_input(
        "Google Knowledge Graph API Key",
        type="password",
        help="Ingresa tu API key de Google Cloud Console"
    )

    if not api_key:
        api_key = st.secrets.get("GOOGLE_API_KEY", "")

    st.divider()

    # Opciones de búsqueda
    st.subheader("🎯 Opciones de Búsqueda")

    lang = st.selectbox(
        "Idioma principal",
        options=["es", "en", "pt", "fr", "de", "it"],
        index=0,
        help="Idioma para los resultados de búsqueda"
    )

    limit = st.slider(
        "Resultados por tipo",
        min_value=1,
        max_value=50,
        value=15,
        help="Número máximo de resultados por cada tipo de entidad"
    )

    types = st.multiselect(
        "Tipos de entidad",
        options=[
            "Organization",
            "Corporation",
            "Person",
            "LocalBusiness",
            "Thing"
        ],
        default=["Organization", "Corporation"],
        help="Tipos de entidades a buscar en Knowledge Graph"
    )

    st.divider()

    # Información adicional
    with st.expander("ℹ️ Información"):
        st.markdown("""
        **¿Cómo funciona?**
        1. Ingresa la URL del medio
        2. Busca en Google Knowledge Graph
        3. Genera URL de perfil público

        **Tipos recomendados para medios:**
        - Organization
        - Corporation
        - Thing (tipo genérico)
        """)

# Contenido principal
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("🌐 URL del Medio")
    site_input = st.text_input(
        "Ingresa la URL del sitio web",
        placeholder="https://www.infobae.com",
        help="URL completa del medio de comunicación"
    )

    # Botones de acción
    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])

    with col_btn1:
        search_button = st.button("🔍 Buscar", type="primary", use_container_width=True)

    with col_btn2:
        if st.button("🧹 Limpiar", use_container_width=True):
            st.rerun()

with col2:
    st.subheader("📊 Estadísticas de Sesión")
    if 'search_history' not in st.session_state:
        st.session_state.search_history = []

    st.metric("Búsquedas realizadas", len(st.session_state.search_history))

    if st.session_state.search_history:
        successful_searches = sum(1 for s in st.session_state.search_history if s.get('success', False))
        st.metric("Búsquedas exitosas", successful_searches)

# Procesamiento de búsqueda
if search_button and site_input.strip():
    if not api_key.strip():
        st.error("⚠️ Se requiere una API Key de Google Knowledge Graph")
    else:
        try:
            target_host = normalize_host(site_input)

            # Agregar a historial
            search_entry = {
                'timestamp': datetime.now(),
                'url': site_input,
                'host': target_host,
                'success': False
            }

            with st.spinner(f"🔍 Buscando información para: **{target_host}**"):
                # Múltiples estrategias de búsqueda
                queries = [target_host, site_input.strip(), target_host.replace('.', ' ')]
                items, seen = [], set()

                progress_bar = st.progress(0)

                for i, q in enumerate(queries):
                    progress_bar.progress((i + 1) / len(queries))
                    res_items = kg_search(q, api_key=api_key.strip(), languages=lang, limit=limit, types=types or None)
                    for it in res_items:
                        rid = (it.get("result") or {}).get("@id")
                        if rid and rid in seen:
                            continue
                        seen.add(rid)
                        items.append(it)

                progress_bar.empty()

                st.info(f"📋 Se encontraron {len(items)} resultados totales")

                choice = choose_best_result(items, target_host)

                if not choice:
                    st.markdown('<div class="result-card warning-card">', unsafe_allow_html=True)
                    st.warning("❌ No se encontró una entidad válida para este sitio")
                    st.markdown("**Sugerencias:**")
                    st.markdown("- Cambia el idioma a 'en' (inglés)")
                    st.markdown("- Agrega 'WebSite' en los tipos de entidad")
                    st.markdown("- Verifica que la URL sea correcta")
                    st.markdown("- Intenta con la homepage principal del sitio")
                    st.markdown('</div>', unsafe_allow_html=True)
                else:
                    res, kgid = choice
                    token = cp_token_from_kgid(kgid)
                    url = cp_url_from_kgid(kgid)

                    search_entry['success'] = True
                    search_entry['kgid'] = kgid
                    search_entry['profile_url'] = url

                    # Resultado exitoso
                    st.markdown('<div class="result-card success-card">', unsafe_allow_html=True)
                    st.success("✅ ¡Perfil encontrado exitosamente!")
                    st.markdown('</div>', unsafe_allow_html=True)

                    # Información del perfil
                    st.subheader("📋 Información del Perfil")

                    col_info1, col_info2 = st.columns(2)

                    with col_info1:
                        st.markdown("**🏢 Datos Básicos**")
                        st.write(f"**Dominio:** `{target_host}`")
                        st.write(f"**Nombre:** {res.get('name', 'N/A')}")
                        st.write(f"**ID Knowledge Graph:** `{kgid}`")

                        # Tipos de entidad
                        entity_types = res.get("@type", [])
                        if entity_types:
                            st.write(f"**Tipos:** {', '.join(entity_types)}")

                    with col_info2:
                        st.markdown("**📝 Descripción**")
                        description = res.get("description", "No disponible")
                        st.write(description)

                        # URL oficial si está disponible
                        official_url = res.get("url")
                        if official_url:
                            st.write(f"**URL Oficial:** [{official_url}]({official_url})")

                    # URL del perfil
                    st.subheader("🔗 URL del Perfil Generada")

                    col_url1, col_url2 = st.columns([3, 1])

                    with col_url1:
                        st.text_input(
                            "URL del Perfil de Google:",
                            value=url,
                            key="profile_url_input",
                            help="Copia esta URL para acceder al perfil público"
                        )

                    with col_url2:
                        st.link_button(
                            "🚀 Abrir Perfil",
                            url,
                            use_container_width=True
                        )

                    # Token técnico
                    with st.expander("🔧 Información Técnica"):
                        st.write("**Token (base64url):**")
                        st.code(token, language="text")

                        st.write("**Resultado completo del Knowledge Graph:**")
                        st.json(res)

                # Actualizar historial
                st.session_state.search_history.append(search_entry)

        except requests.HTTPError as e:
            st.error("🚫 Error HTTP al consultar Knowledge Graph API")
            st.error("Verifica que tu API Key sea correcta y tenga permisos")
            with st.expander("Ver detalles del error"):
                st.exception(e)

        except requests.RequestException as e:
            st.error("🌐 Error de conexión al consultar Knowledge Graph API")
            with st.expander("Ver detalles del error"):
                st.exception(e)

        except Exception as e:
            st.error("❌ Error inesperado al procesar la solicitud")
            with st.expander("Ver detalles del error"):
                st.exception(e)

# Historial de búsquedas
if st.session_state.search_history:
    st.divider()
    st.subheader("📈 Historial de Búsquedas")

    # Crear DataFrame para mostrar historial
    history_data = []
    for entry in reversed(st.session_state.search_history[-10:]):  # Últimos 10
        history_data.append({
            'Timestamp': entry['timestamp'].strftime('%H:%M:%S'),
            'Dominio': entry['host'],
            'Estado': '✅ Exitoso' if entry['success'] else '❌ Fallido',
            'KG ID': entry.get('kgid', 'N/A')
        })

    if history_data:
        df = pd.DataFrame(history_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        if st.button("🗑️ Limpiar Historial"):
            st.session_state.search_history = []
            st.rerun()

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #666; padding: 1rem;'>
    <p>🔍 <strong>Generador de URLs de Perfiles - Infobae</strong></p>
    <p>Herramienta para búsqueda de perfiles de medios usando Google Knowledge Graph API</p>
</div>
""", unsafe_allow_html=True)