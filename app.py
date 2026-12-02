import streamlit as st
import requests
import math
from datetime import date

st.set_page_config(page_title="Fotbal Stats & Live", page_icon="⚽", layout="centered")

API_KEY = "0b6f71214c77548c7fe62ea2b99de329"
BASE_URL = "https://" + "v3.football." + "api-sports.io"
headers = {'x-apisports-key': API_KEY}

def poisson(k, lamb):
    return (lamb ** k) * math.exp(-lamb) / math.factorial(k)

@st.cache_data(ttl=1800)
def get_meciuri(data_str):
    res = requests.get(f"{BASE_URL}/fixtures?date={data_str}", headers=headers).json()
    return res.get('response', []), res.get('errors', {})

@st.cache_data(ttl=3600)
def get_predictii(fixture_id):
    res = requests.get(f"{BASE_URL}/predictions?fixture={fixture_id}", headers=headers).json()
    return res.get('response', []), res.get('errors', {})

@st.cache_data(ttl=86400)
def get_lot_jucatori(team_id):
    res = requests.get(f"{BASE_URL}/players/squads?team={team_id}", headers=headers).json()
    return res.get('response', [])

def get_live_data(fixture_id):
    res = requests.get(f"{BASE_URL}/fixtures?id={fixture_id}", headers=headers).json()
    return res.get('response', []), res.get('errors', {})

st.title("⚽ Fotbal Pro Stats & Live")

mod_afisare = st.radio("Ce vrei să vezi?", ["📅 Meciurile Zilei", "🔴 Doar Meciuri LIVE acum"], horizontal=True)

if mod_afisare == "🔴 Doar Meciuri LIVE acum":
    raw = requests.get(f"{BASE_URL}/fixtures?live=all", headers=headers).json()
    meciuri, erori = raw.get('response', []), raw.get('errors', {})
else:
    data_selectata = st.date_input("Alege data:", value=date.today())
    meciuri, erori = get_meciuri(str(data_selectata))

if erori:
    st.error(f"Mesaj API: {erori}")
elif not meciuri:
    st.warning("Nu există meciuri disponibile momentan.")
else:
    ligi = sorted(list(set(f"{m['league']['country']} - {m['league']['name']}" for m in meciuri)))
    liga_aleasa = st.selectbox("🏆 Alege Competiția:", ligi)
    
    meciuri_liga = [m for m in meciuri if f"{m['league']['country']} - {m['league']['name']}" == liga_aleasa]
    optiuni_meciuri = {
        f"{m['teams']['home']['name']} vs {m['teams']['away']['name']} ({m['fixture']['status']['short']} - {m['fixture']['date'][11:16]})": m 
        for m in meciuri_liga
    }
    
    meci_nume = st.selectbox("⚔️ Alege Meciul:", list(optiuni_meciuri.keys()))
    meci = optiuni_meciuri[meci_nume]
    
    fixture_id = meci['fixture']['id']
    home_id = meci['teams']['home']['id']
    away_id = meci['teams']['away']['id']
    home_name = meci['teams']['home']['name']
    away_name = meci['teams']['away']['name']
    arbitru = meci['fixture']['referee'] or "Neanunțat încă"

    col1, col2 = st.columns(2)
    with col1:
        st.image(meci['teams']['home']['logo'], width=55)
        st.subheader(home_name)
    with col2:
        st.image(meci['teams']['away']['logo'], width=55)
        st.subheader(away_name)
        
    st.info(f"👨‍⚖️ **Arbitru:** {arbitru}")

    tab_live, tab1, tab2, tab3 = st.tabs(["🔴 LIVE", "🎯 Predicții", "📊 Echipe & H2H", "🏃‍♂️ Jucători"])

    with tab_live:
        if st.button("🔄 Actualizează Scor & Statistici Live", type="primary", use_container_width=True):
            live_res, err_live = get_live_data(fixture_id)
            if err_live:
                st.error(f"Eroare API: {err_live}")
            elif live_res:
                info = live_res[0]
                status = info['fixture']['status']['long']
                minut = info['fixture']['status']['elapsed'] or 0
                gol_h = info['goals']['home'] if info['goals']['home'] is not None else 0
                gol_a = info['goals']['away'] if info['goals']['away'] is not None else 0
                
                st.markdown(f"### ⏱️ {status} ({minut}')")
                st.markdown(f"## {home_name} **{gol_h} - {gol_a}** {away_name}")
                
                stats_live = info.get('statistics', [])
                if len(stats_live) == 2:
                    st.markdown("#### 📈 Statistici în Timp Real")
                    s_h = {item['type']: (item['value'] or 0) for item in stats_live[0]['statistics']}
                    s_a = {item['type']: (item['value'] or 0) for item in stats_live[1]['statistics']}
                    
                    indicatori = [
                        ("Ball Possession", "Posesie"),
                        ("Total Shots", "Șuturi Totale"),
                        ("Shots on Goal", "Șuturi pe Poartă"),
                        ("Corner Kicks", "🚩 Cornere"),
                        ("Yellow Cards", "🟨 Cartonașe Galbene"),
                        ("Red Cards", "🟥 Cartonașe Roșii"),
                        ("Fouls", "Faulturi")
                    ]
                    for cheie, eticheta in indicatori:
                        st.write(f"**{eticheta}:** {s_h.get(cheie, 0)} — {s_a.get(cheie, 0)}")
                else:
                    st.info("Statisticile live (cornere, posesie, șuturi) apar după fluierul de start.")
                    
                evenimente = info.get('events', [])
                if evenimente:
                    st.markdown("#### ⚡ Evenimente Meci")
                    for ev in evenimente:
                        min_ev = ev['time']['elapsed']
                        echipa_ev = ev['team']['name']
                        jucator_ev = ev['player']['name']
                        tip_ev = ev['type']
                        detaliu_ev = ev['detail']
                        st.write(f"**{min_ev}'** [{echipa_ev}] {tip_ev} ({detaliu_ev}) — {jucator_ev}")

    with tab1:
        if st.button("Calculează Predicțiile Meciului", use_container_width=True):
            pred_list, err_pred = get_predictii(fixture_id)
            if err_pred:
                st.error(f"Eroare API: {err_pred}")
            elif pred_list and len(pred_list) > 0:
                p_data = pred_list[0]
                procente = p_data.get('predictions', {}).get('percent', {})
                sfat = p_data.get('predictions', {}).get('advice', '-')
                st.success(f"💡 **Recomandare:** {sfat}")
                
                c1, c2, c3 = st.columns(3)
                c1.metric("1 (Gazde)", procente.get('home', '0%'))
                c2.metric("X (Egal)", procente.get('draw', '0%'))
                c3.metric("2 (Oaspeți)", procente.get('away', '0%'))
                
                h_stats = p_data.get('teams', {}).get('home', {}).get('league', {}).get('goals', {})
                a_stats = p_data.get('teams', {}).get('away', {}).get('league', {}).get('goals', {})
                gf_h = float(h_stats.get('for', {}).get('average', {}).get('total') or 1.2)
                ga_h = float(h_stats.get('against', {}).get('average', {}).get('total') or 1.1)
                gf_a = float(a_stats.get('for', {}).get('average', {}).get('total') or 1.1)
                ga_a = float(a_stats.get('against', {}).get('average', {}).get('total') or 1.2)

                xg_h, xg_a = (gf_h + ga_a) / 2, (gf_a + ga_h) / 2
                over25, gg = 0, 0
                for h in range(7):
                    for a in range(7):
                        prob = poisson(h, xg_h) * poisson(a, xg_a)
                        if h + a > 2.5: over25 += prob
                        if h > 0 and a > 0: gg += prob

                h_cards = p_data.get('teams', {}).get('home', {}).get('league', {}).get('cards', {}).get('yellow', {})
                a_cards = p_data.get('teams', {}).get('away', {}).get('league', {}).get('cards', {}).get('yellow', {})
                tot_h_c = sum((v.get('total') or 0) for v in h_cards.values()) if isinstance(h_cards, dict) else 15
                tot_a_c = sum((v.get('total') or 0) for v in a_cards.values()) if isinstance(a_cards, dict) else 15
                mj_h = p_data.get('teams', {}).get('home', {}).get('league', {}).get('fixtures', {}).get('played', {}).get('total') or 10
                mj_a = p_data.get('teams', {}).get('away', {}).get('league', {}).get('fixtures', {}).get('played', {}).get('total') or 10
                
                est_cart = round((tot_h_c / mj_h) + (tot_a_c / mj_a), 1)
                est_cornere = round(8.5 + (xg_h + xg_a) * 0.7, 1)

                m1, m2 = st.columns(2)
                m1.metric("Peste 2.5 Goluri", f"{over25*100:.1f}%")
                m2.metric("Ambele Marchează (GG)", f"{gg*100:.1f}%")
                m3, m4 = st.columns(2)
                m3.metric("🚩 Estimare Cornere", f"~{est_cornere}")
                m4.metric("🟨 Estimare Cartonașe", f"~{est_cart}")
            else:
                st.warning("⚠️ API-ul nu are încă statistici de predicție generate pentru acest meci (se întâmplă uneori la meciurile de Cupă). Încearcă un meci de campionat (ex: Premier League, La Liga, Serie A)!")

    with tab2:
        pred_list, _ = get_predictii(fixture_id)
        if pred_list:
            comp = pred_list[0].get('comparison', {})
            st.markdown("#### 📊 Comparație Directă")
            for criteriu, valori in comp.items():
                st.write(f"**{criteriu.capitalize()}**: {home_name} ({valori.get('home')}) vs {away_name} ({valori.get('away')})")
            
            h2h = pred_list[0].get('h2h', [])
            if h2h:
                st.markdown("#### ⚔️ Ultimele Meciuri Directe (H2H)")
                for m_h2h in h2h[:5]:
                    d_m = m_h2h['fixture']['date'][:10]
                    t_h = m_h2h['teams']['home']['name']
                    t_a = m_h2h['teams']['away']['name']
                    g_h = m_h2h['goals']['home']
                    g_a = m_h2h['goals']['away']
                    st.write(f"• {d_m}: **{t_h} {g_h} - {g_a} {t_a}**")
        else:
            st.info("Datele comparative nu sunt disponibile pentru acest meci.")

    with tab3:
        echipa_lot = st.radio("Alege echipa:", [home_name, away_name], horizontal=True)
        id_ales = home_id if echipa_lot == home_name else away_id
        lot = get_lot_jucatori(id_ales)
