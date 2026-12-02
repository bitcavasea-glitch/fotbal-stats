import streamlit as st
import requests
import urllib3
import math
from datetime import date

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

st.set_page_config(page_title="Fotbal Stats & Live", page_icon="⚽", layout="centered")

API_KEY = st.secrets["API_KEY"]
BASE_URL = api."https://api.football-data.org/v4"
headers = {'X-Auth-Token': API_KEY}

def poisson(k, lamb):
    return (lamb ** k) * math.exp(-lamb) / math.factorial(k)

@st.cache_data(ttl=600)
def get_meciuri(data_str):
    res = requests.get(f"{BASE_URL}/matches?dateFrom={data_str}&dateTo={data_str}", headers=headers, verify=False)
    if res.status_code != 200:
        return [], res.text
    return res.json().get('matches', []), None

@st.cache_data(ttl=3600)
def get_clasament(comp_code):
    res = requests.get(f"{BASE_URL}/competitions/{comp_code}/standings", headers=headers, verify=False)
    if res.status_code != 200:
        return []
    standings = res.json().get('standings', [])
    return standings[0].get('table', []) if standings else []

@st.cache_data(ttl=3600)
def get_h2h(match_id):
    res = requests.get(f"{BASE_URL}/matches/{match_id}/head2head?limit=6", headers=headers, verify=False)
    if res.status_code != 200:
        return {}
    return res.json()

@st.cache_data(ttl=86400)
def get_echipa(team_id):
    res = requests.get(f"{BASE_URL}/teams/{team_id}", headers=headers, verify=False)
    if res.status_code != 200:
        return {}
    return res.json()

def get_live_match(match_id):
    res = requests.get(f"{BASE_URL}/matches/{match_id}", headers=headers, verify=False)
    if res.status_code != 200:
        return {}
    return res.json()

st.title("⚽ Fotbal Pro Stats & Live")

data_selectata = st.date_input("📅 Alege data meciurilor:", value=date.today())
meciuri, eroare = get_meciuri(str(data_selectata))

if eroare:
    st.error(f"Eroare conectare API: {eroare}")
elif not meciuri:
    st.warning("Nu sunt meciuri programate în ligile principale pentru această dată. Încearcă o altă zi.")
else:
    ligi = sorted(list(set(f"{m['area']['name']} - {m['competition']['name']}" for m in meciuri)))
    liga_aleasa = st.selectbox("🏆 Alege Competiția:", ligi)
    
    meciuri_liga = [m for m in meciuri if f"{m['area']['name']} - {m['competition']['name']}" == liga_aleasa]
    optiuni_meciuri = {
        f"{m['homeTeam']['name']} vs {m['awayTeam']['name']} ({m['status']} - {m['utcDate'][11:16]} UTC)": m 
        for m in meciuri_liga
    }
    
    meci_nume = st.selectbox("⚔️ Alege Meciul:", list(optiuni_meciuri.keys()))
    meci = optiuni_meciuri[meci_nume]
    
    match_id = meci['id']
    comp_code = meci['competition']['code']
    home_id = meci['homeTeam']['id']
    away_id = meci['awayTeam']['id']
    home_name = meci['homeTeam']['name']
    away_name = meci['awayTeam']['name']
    arbitri = ", ".join([r['name'] for r in meci.get('referees', []) if r.get('type') == 'REFEREE']) or "Neanunțat încă"

    col1, col2 = st.columns(2)
    with col1:
        if meci['homeTeam'].get('crest'):
            st.image(meci['homeTeam']['crest'], width=55)
        st.subheader(home_name)
    with col2:
        if meci['awayTeam'].get('crest'):
            st.image(meci['awayTeam']['crest'], width=55)
        st.subheader(away_name)
        
    st.info(f"👨‍⚖️ **Arbitru:** {arbitri}")

    tab_live, tab1, tab2, tab3 = st.tabs(["🔴 LIVE", "🎯 Predicții", "📊 Clasament & H2H", "🏃‍♂️ Jucători"])

    with tab_live:
        if st.button("🔄 Actualizează Scor & Date Live", type="primary", use_container_width=True):
            info = get_live_match(match_id)
            if info:
                status = info.get('status', '-')
                scor = info.get('score', {}).get('fullTime', {})
                pauza = info.get('score', {}).get('halfTime', {})
                gol_h = scor.get('home') if scor.get('home') is not None else 0
                gol_a = scor.get('away') if scor.get('away') is not None else 0
                
                st.markdown(f"### ⏱️ Status: {status}")
                st.markdown(f"## {home_name} **{gol_h} - {gol_a}** {away_name}")
                if pauza.get('home') is not None:
                    st.caption(f"Scor la pauză: {pauza.get('home')} - {pauza.get('away')}")
                
                stadion = info.get('venue') or "Nespecificat"
                st.write(f"🏟️ **Stadion:** {stadion}")

    with tab1:
        if st.button("Calculează Predicțiile Meciului", use_container_width=True):
            tabel = get_clasament(comp_code)
            stat_h = next((row for row in tabel if row['team']['id'] == home_id), None)
            stat_a = next((row for row in tabel if row['team']['id'] == away_id), None)
            
            if stat_h and stat_a:
                mj_h = max(stat_h['playedGames'], 1)
                mj_a = max(stat_a['playedGames'], 1)
                
                gf_h = stat_h['goalsFor'] / mj_h
                ga_h = stat_h['goalsAgainst'] / mj_h
                gf_a = stat_a['goalsFor'] / mj_a
                ga_a = stat_a['goalsAgainst'] / mj_a
                
                xg_h = ((gf_h + ga_a) / 2) * 1.15
                xg_a = ((gf_a + ga_h) / 2) * 0.90
                
                p1, px, p2, over25, gg = 0, 0, 0, 0, 0
                for h in range(7):
                    for a in range(7):
                        prob = poisson(h, xg_h) * poisson(a, xg_a)
                        if h > a: p1 += prob
                        elif h == a: px += prob
                        else: p2 += prob
                        if h + a > 2.5: over25 += prob
                        if h > 0 and a > 0: gg += prob

                est_cornere = round(8.2 + (xg_h + xg_a) * 0.85, 1)
                est_cart = round(3.4 + (abs(stat_h['position'] - stat_a['position']) * 0.08), 1)

                st.markdown("#### 🏆 Probabilități Rezultat (1X2)")
                c1, c2, c3 = st.columns(3)
                c1.metric("1 (Gazde)", f"{p1*100:.1f}%")
                c2.metric("X (Egal)", f"{px*100:.1f}%")
                c3.metric("2 (Oaspeți)", f"{p2*100:.1f}%")

                st.markdown("#### ⚽ Goluri, Cornere & Cartonașe")
                m1, m2 = st.columns(2)
                m1.metric("Peste 2.5 Goluri", f"{over25*100:.1f}%")
                m2.metric("Ambele Marchează (GG)", f"{gg*100:.1f}%")
                m3, m4 = st.columns(2)
                m3.metric("🚩 Estimare Cornere", f"~{est_cornere}")
                m4.metric("🟨 Estimare Cartonașe", f"~{est_cart}")
            else:
                st.warning("Statisticile de campionat nu sunt disponibile pentru această fază a competiției.")

    with tab2:
        h2h_data = get_h2h(match_id)
        meciuri_directe = h2h_data.get('matches', [])
        if meciuri_directe:
            st.markdown("#### ⚔️ Ultimele Meciuri Directe (H2H)")
            for m_d in meciuri_directe[:5]:
                d_str = m_d['utcDate'][:10]
                t1 = m_d['homeTeam']['name']
                t2 = m_d['awayTeam']['name']
                g1 = m_d['score']['fullTime']['home']
                g2 = m_d['score']['fullTime']['away']
                st.write(f"• {d_str}: **{t1} {g1} - {g2} {t2}**")
        
        tabel = get_clasament(comp_code)
        if tabel:
            st.markdown("#### 🏆 Clasament Competiție")
            for row in tabel[:10]:
                st.write(f"**{row['position']}.** {row['team']['name']} — **{row['points']} pct** ({row['playedGames']} mj)")

    with tab3:
        echipa_lot = st.radio("Alege echipa:", [home_name, away_name], horizontal=True)
        id_ales = home_id if echipa_lot == home_name else away_id
        date_echipa = get_echipa(id_ales)
        lot = date_echipa.get('squad', [])
        if lot:
            st.write(f"**Antrenor:** {date_echipa.get('coach', {}).get('name', 'Necunoscut')}")
            for j in lot:
                st.write(f"• **{j['name']}** — {j.get('position', '-')} ({j.get('nationality', '-')})")
        else:
            st.info("Lotul nu este disponibil momentan.")
